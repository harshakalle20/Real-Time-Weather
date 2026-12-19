from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
from app.models import User

def register_user(username, password):
    """
    Handles user registration logic.
    Returns a tuple: (success_boolean, message)
    """
    # Check if username already exists
    if User.query.filter_by(username=username).first():
        return False, "Username already exists."

    # Hash the password for security
    hashed_password = generate_password_hash(password)
    
    # Create and save the new user
    new_user = User(username=username, password_hash=hashed_password)
    try:
        db.session.add(new_user)
        db.session.commit()
        return True, "Registration successful! Please log in."
    except Exception as e:
        db.session.rollback()
        return False, "An error occurred during registration."

def authenticate_user(username, password):
    """
    Handles user login logic.
    Returns the User object if successful, otherwise None.
    """
    user = User.query.filter_by(username=username).first()
    
    # Check if user exists and password matches
    if user and check_password_hash(user.password_hash, password):
        return user
        
    return None