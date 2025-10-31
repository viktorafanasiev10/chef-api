"""Business logic for user operations."""

from datetime import datetime

from fastapi import FastAPI

from app.db.mongodb import get_user_collection
from app.models.user import User, UserCreate
from app.utils.serializers import serialize_user


async def create_user(app: FastAPI, user: UserCreate) -> User:
    """Persist a new user and return the created record."""
    users = get_user_collection(app)
    now = datetime.utcnow()
    document = {
        "email": user.email,
        "hash": user.hash,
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

