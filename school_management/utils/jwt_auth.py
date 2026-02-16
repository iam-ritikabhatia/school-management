import jwt
import frappe
from datetime import datetime, timedelta
from functools import wraps

def generate_token(user):
    secret = frappe.get_hooks("jwt_secret")[0]
    expiry_hours = int(frappe.get_hooks("jwt_expiry_hours")[0])

    payload = {
        "user": user,
        "exp": datetime.utcnow() + timedelta(hours=expiry_hours)
    }

    token = jwt.encode(payload, secret, algorithm="HS256")
    return token


def verify_token(token):
    secret = frappe.get_hooks("jwt_secret")[0]

    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload["user"]
    except Exception:
        return None




def require_teacher(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        auth = frappe.get_request_header("Authorization")

        if not auth or not auth.startswith("Bearer "):
            frappe.throw("Missing JWT token", frappe.PermissionError)

        token = auth.split(" ")[1]
        user = verify_token(token)

        if not user:
            frappe.throw("Invalid or expired token", frappe.PermissionError)

        roles = frappe.get_roles(user)

        if "Teacher" not in roles:
            frappe.throw("Only teachers allowed", frappe.PermissionError)

        frappe.set_user(user)

        return func(*args, **kwargs)

    return wrapper


def jwt_authenticate():
    """
    Custom JWT authentication for Frappe
    Runs BEFORE Frappe auth
    """

    auth = frappe.get_request_header("Authorization")

    if not auth or not auth.startswith("Bearer "):
        return  

    token = auth.split(" ")[1]
    user = verify_token(token)

    if not user:
        frappe.throw("Invalid or expired JWT", frappe.AuthenticationError)

    
    frappe.set_user(user)
