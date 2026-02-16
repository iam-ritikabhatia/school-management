import frappe
from frappe import _
from frappe.utils import nowdate
from school_management.utils.jwt_auth import generate_token, require_teacher



@frappe.whitelist(allow_guest=True)
def teacher_login(username, password):

    if not frappe.db.exists("User", username):
        frappe.throw("User not found")

    if not frappe.utils.password.check_password(username, password):
        frappe.throw("Invalid password")

    roles = frappe.get_roles(username)

    if "Teacher" not in roles:
        frappe.throw("Not a teacher account")

    token = generate_token(username)

    return {
        "status": "success",
        "token": token,
        "user": username
    }

@frappe.whitelist(allow_guest=True)
@require_teacher
def create_attendance(student=None, attendance_date=None, status=None, **kwargs):

    if not student or not attendance_date:
        frappe.throw("student and attendance_date required")

    doc = frappe.get_doc({
        "doctype": "Attendance",
        "student": student,
        "attendance_date": attendance_date,
        "status": status
    })

    doc.insert()
    doc.submit()   # ✅ auto submit
    frappe.db.commit()

    return {
        "status": "success",
        "name": doc.name,
        "docstatus": doc.docstatus
    }


@frappe.whitelist(allow_guest=True)
@require_teacher
def create_exam_result(student=None, subject=None, marks=None, **kwargs):

    doc = frappe.get_doc({
        "doctype": "Exam Result",
        "student": student,
        "subject": subject,
        "marks": marks
    })

    doc.insert()

    return {"status": "success", "name": doc.name}




@frappe.whitelist(allow_guest=True)
def create_student(student_name=None, student_class=None, date_of_birth=None):

    if not student_name:
        frappe.throw(_("student_name is required"))

    try:
        student = frappe.get_doc({
            "doctype": "Student",
            "student_name": student_name,
            "student_class": student_class,
            "date_of_birth": date_of_birth
        })

        student.insert(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Student created successfully",
            "student_id": student.name,
            "student_name": student.student_name
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Student API Error")
        return {
            "status": "error",
            "message": str(e)
        }


@frappe.whitelist(allow_guest=True)
def get_student(name=None):

    if not name:
        frappe.throw(_("Student ID (name) is required"))

    try:
        student = frappe.get_doc("Student", name)

        return {
            "status": "success",
            "data": student.as_dict()
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def update_student(name=None, student_name=None, student_class=None, date_of_birth=None):

    if not name:
        frappe.throw(_("Student ID (name) is required"))

    try:
        student = frappe.get_doc("Student", name)

        if student_name:
            student.student_name = student_name
        if student_class:
            student.student_class = student_class
        if date_of_birth:
            student.date_of_birth = date_of_birth

        student.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Student updated successfully"
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def delete_student(name=None):

    if not name:
        frappe.throw(_("Student ID (name) is required"))

    try:
        frappe.delete_doc("Student", name, ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Student deleted successfully"
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def list_students():

    try:
        students = frappe.get_all(
            "Student",
            fields=["name", "student_name", "student_class"],
            order_by="creation desc"
        )

        return {
            "status": "success",
            "count": len(students),
            "data": students
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def check_consecutive_absence():
    """
    Check if any student is absent for 3 consecutive days
    and send email reminder to parent.
    """

    students = frappe.get_all("Student", fields=["name", "student_name", "parent_email"])

    for student in students:

        
        attendance = frappe.get_all(
            "Attendance",
            filters={"student": student.name},
            fields=["attendance_date", "status"],
            order_by="attendance_date desc",
            limit=3
        )

        if len(attendance) < 3:
            continue

        
        if all(a.status == "Absent" for a in attendance):

            if student.parent_email:
                frappe.sendmail(
                    recipients=[student.parent_email],
                    subject="Attendance Alert",
                    message=f"""
                        Dear Parent,

                        Your child {student.student_name} 
                        has been absent for 3 consecutive days.

                        Please contact school administration.

                        Regards,
                        School Management
                    """
                )

                frappe.log_error(
                    f"Reminder sent to {student.parent_email}",
                    "Attendance Alert Log"
                )


def calculate_result(doc, method):

    total = 0
    max_marks = 0

    for item in doc.items:
        marks = item.marks or 0
        total += marks
        max_marks += 100

        if marks >= 90:
            item.grade = "A+"
        elif marks >= 75:
            item.grade = "A"
        elif marks >= 60:
            item.grade = "B"
        elif marks >= 50:
            item.grade = "C"
        else:
            item.grade = "Fail"

   
    doc.set("total_marks", total)

    if max_marks > 0:
        doc.set("percentage", round((total / max_marks) * 100, 2))
    else:
        doc.set("percentage", 0)

    if doc.percentage >= 90:
        doc.set("final_grade", "A+")
    elif doc.percentage >= 75:
        doc.set("final_grade", "A")
    elif doc.percentage >= 60:
        doc.set("final_grade", "B")
    elif doc.percentage >= 50:
        doc.set("final_grade", "C")
    else:
        doc.set("final_grade", "Fail")



def calculate_school_dashboard():
    """
    Background job to calculate dashboard statistics
    """

    total_students = frappe.db.count("Student")
    total_teachers = frappe.db.count("Teacher")

    attendance = frappe.db.sql("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present
        FROM `tabAttendance`
    """, as_dict=True)[0]

    avg_attendance = 0
    if attendance.total:
        avg_attendance = round((attendance.present / attendance.total) * 100, 2)

    
    frappe.cache().set("school_dashboard", {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "avg_attendance": avg_attendance
    })

@frappe.whitelist()
def enqueue_dashboard_job():
    frappe.enqueue(
        "school_management.api.calculate_school_dashboard",
        queue="long",
        timeout=300
    )
    return {"status": "queued"}


@frappe.whitelist()
def get_dashboard_data():
    return frappe.cache().get("school_dashboard") or {}
