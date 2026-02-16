import frappe
print(" ATTENDANCE REPORT FILE LOADED ")
def get_context(context):
    print(" FUNCTION EXECUTED ")

    student_class = (frappe.form_dict.get("student_class") or "").strip()

    print("CLASS VALUE:", repr(student_class))   

    if not student_class:
        context.students = []
        return context

    students = frappe.get_all(
        "Student",
        filters={"student_class": student_class},
        fields=["name", "student_name"],
        ignore_permissions=True
    )

    print("STUDENTS FOUND:", len(students))   
    print("STUDENTS LIST:", students)         

    report_data = []

    for student in students:
        print("CHECKING STUDENT:", student.name)  

        attendance_records = frappe.get_all(
            "Attendance",
            filters={
                "student": student.name,
                "docstatus": 1
            },
            fields=["status"],
            ignore_permissions=True
        )

        print("ATTENDANCE RECORDS:", attendance_records)  

        total_days = len(attendance_records)
        present_days = len([a for a in attendance_records if a.status == "Present"])

        percentage = 0
        if total_days > 0:
            percentage = round((present_days / total_days) * 100, 2)

        report_data.append({
            "student_name": student.student_name,
            "total_days": total_days,
            "present_days": present_days,
            "percentage": percentage
        })

    context.students = report_data
    context.selected_class = student_class

    return context
