from werkzeug.security import generate_password_hash, check_password_hash

from database import create_user, get_user_by_email


def register_user(name, email, password):
    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return False, "All fields are required."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    hashed_password = generate_password_hash(password)

    success = create_user(name, email, hashed_password)

    if not success:
        return False, "This email is already registered."

    return True, "Registration successful!"


def authenticate_user(email, password):
    email = email.strip().lower()

    user = get_user_by_email(email)

    if user and check_password_hash(user["password"], password):
        return user

    return None