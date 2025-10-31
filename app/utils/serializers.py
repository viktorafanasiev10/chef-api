"""Helpers to normalise database documents returned to clients."""

from __future__ import annotations

from typing import Any

from app.models.user import User


def serialize_user(document: dict[str, Any]) -> User:
    """Convert a raw MongoDB document into a User response model."""
    return User(
        id=str(document["_id"]),
        email=document["email"],
        hash=document["hash"],
        first_name=document["first_name"],
        last_name=document["last_name"],
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )

