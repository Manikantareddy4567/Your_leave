"""
services/auth_service.py
Handles user credential verification and password hashing.
"""

import hashlib
from src.db import repository as repo
from src.models.exceptions import AuthenticationError

def hash_password(password: str) -> str:
    """Hash password using SHA-256."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def login_user(email: str, password: str) -> dict:
    """
    Authenticate an employee by email and password.
    Returns employee details (excluding password_hash) if successful,
    or raises AuthenticationError.
    """
    if not email or not password:
        raise AuthenticationError("Email and password are required.")
    
    email_clean = email.strip().lower()
    employee = repo.get_employee_by_email(email_clean)
    
    if not employee:
        raise AuthenticationError("Invalid email or password.")
    
    # Hash the input password and compare
    input_hash = hash_password(password)
    if employee["password_hash"] != input_hash:
        raise AuthenticationError("Invalid email or password.")
        
    # Return user details without password_hash
    user_data = dict(employee)
    user_data.pop("password_hash", None)
    return user_data
