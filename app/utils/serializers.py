"""Helpers to normalise database documents returned to clients."""

from __future__ import annotations

from typing import Any

from app.models.recipe import RecipeInDB, RecipePublic
from app.models.user import UserInDB, UserPublic


def serialize_user(document: dict[str, Any]) -> UserInDB:
    """Convert a raw MongoDB document into a User instance with hashed data."""
    return UserInDB(
        id=str(document["_id"]),
        email=document["email"],
        hash=document["hash"],
        first_name=document["first_name"],
        last_name=document["last_name"],
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )


def to_public_user(user: UserInDB) -> UserPublic:
    """Strip sensitive fields before returning user data to clients."""
    return UserPublic.model_validate(user.model_dump(exclude={"hash"}))


def serialize_recipe(document: dict[str, Any]) -> RecipeInDB:
    """Convert a raw MongoDB document into a Recipe instance."""
    return RecipeInDB(
        id=str(document["_id"]),
        name=document["name"],
        description=document.get("description"),
        ingredients=document.get("ingredients", []),
        estimated_time_minutes=document.get("estimated_time_minutes"),
        text=document["text"],
        images=document.get("images", []),
        video=document.get("video"),
        link=document.get("link"),
        tags=document.get("tags", []),
        category=document["category"],
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )


def to_public_recipe(recipe: RecipeInDB) -> RecipePublic:
    """Return a recipe representation safe for clients."""
    return RecipePublic.model_validate(recipe.model_dump())
