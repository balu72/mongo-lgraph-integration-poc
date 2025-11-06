"""Simple authentication for the POC."""

# Hardcoded users for POC
USERS = {
    "User1": "Test@123",
    "User2": "Test@123",
    "User3": "Test@123",
    "User4": "Test@123",
    "User5": "Test@123"
}

def authenticate(username: str, password: str) -> bool:
    """
    Authenticate a user.
    
    Args:
        username: Username to authenticate
        password: Password to verify
    
    Returns:
        True if authentication successful, False otherwise
    """
    return username in USERS and USERS[username] == password

def is_valid_user(username: str) -> bool:
    """
    Check if a username is valid.
    
    Args:
        username: Username to check
    
    Returns:
        True if valid user, False otherwise
    """
    return username in USERS
