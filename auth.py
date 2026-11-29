
import os
from datetime import datetime, timedelta, timezone
from functools import wraps

from jose import jwt, JWTError
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("SECRET_KEY is missing in .env file")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


# 1. CREATE JWT ACCESS TOKEN
def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


# 2. VERIFY JWT ACCESS TOKEN
def verify_access_token(token: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        return payload

    except JWTError:
        return None


# 3. DEFINE USER ROLES
VALID_ROLES = [
    "admin",
    "project_manager",
    "developer"
]


# 4. CHECK USER ROLE
def has_role(user_role: str, allowed_roles: list):
    return user_role in allowed_roles


# 5. CHECK PROJECT PERMISSIONS
def can_manage_project(user_role: str):
    return user_role in ["admin", "project_manager"]


def can_assign_issue(user_role: str):
    return user_role in ["admin", "project_manager"]


def can_update_issue(user_role: str):
    return user_role in [
        "admin",
        "project_manager",
        "developer"
    ]


def can_add_comment(user_role: str):
    return user_role in VALID_ROLES
