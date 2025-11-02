"""Business logic for user operations."""

from datetime import datetime
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException, status

from app.core.security import hash_password, verify_password
from app.db.mongodb import get_user_collection
from app.models.user import UserInDB, UserCreate, UserLogin
from app.utils.serializers import serialize_user


async def create_user(app: FastAPI, user: UserCreate) -> UserInDB:
    """Persist a new user and return the created record."""
    users = get_user_collection(app)
    existing = await users.find_one({"email": user.email})
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists",
        )

    now = datetime.utcnow()
    document = {
        "email": user.email,
        "hash": hash_password(user.password),
        "first_name": user.first_name,
        "last_name": user.last_name,
        "created_at": now,
        "updated_at": now,
    }
    result = await users.insert_one(document)
    created = await users.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to load user after creation")
    return serialize_user(created)


async def get_user_by_email(app: FastAPI, email: str) -> Optional[UserInDB]:
    users = get_user_collection(app)
    document = await users.find_one({"email": email})
    if document is None:
        return None
    return serialize_user(document)


async def get_user_by_id(app: FastAPI, user_id: str) -> Optional[UserInDB]:
    users = get_user_collection(app)
    try:
        object_id = ObjectId(user_id)
    except (InvalidId, TypeError):
        return None
    document = await users.find_one({"_id": object_id})
    if document is None:
        return None
    return serialize_user(document)


async def authenticate_user(app: FastAPI, login_data: UserLogin) -> UserInDB:
    users = get_user_collection(app)
    document = await users.find_one({"email": login_data.email})
    if document is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not verify_password(login_data.password, document["hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    return serialize_user(document)
