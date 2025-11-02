"""Business logic for recipe operations."""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any, Optional, Sequence

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI

from app.db.mongodb import get_recipe_collection
from app.models.recipe import RecipeCreate, RecipeInDB
from app.utils.serializers import serialize_recipe


async def create_recipe(app: FastAPI, recipe: RecipeCreate) -> RecipeInDB:
    """Persist a new recipe and return the created record."""
    recipes = get_recipe_collection(app)
    now = datetime.utcnow()
    document = recipe.model_dump()
    document.update({"created_at": now, "updated_at": now})
    result = await recipes.insert_one(document)
    created = await recipes.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to load recipe after creation")
    return serialize_recipe(created)


async def get_recipe_by_id(app: FastAPI, recipe_id: str) -> Optional[RecipeInDB]:
    recipes = get_recipe_collection(app)
    try:
        object_id = ObjectId(recipe_id)
    except (InvalidId, TypeError):
        return None
    document = await recipes.find_one({"_id": object_id})
    if document is None:
        return None
    return serialize_recipe(document)


async def list_unique_tags(app: FastAPI, search: Optional[str] = None) -> list[str]:
    recipes = get_recipe_collection(app)
    filter_query: dict[str, Any] = {}
    if search:
        filter_query["tags"] = {"$regex": search, "$options": "i"}
    distinct_tags = await recipes.distinct("tags", filter_query or None)
    if search:
        pattern = re.compile(search, re.IGNORECASE)
        distinct_tags = [tag for tag in distinct_tags if isinstance(tag, str) and pattern.search(tag)]
    else:
        distinct_tags = [tag for tag in distinct_tags if isinstance(tag, str)]
    return sorted(distinct_tags)


async def list_unique_categories(app: FastAPI, search: Optional[str] = None) -> list[str]:
    recipes = get_recipe_collection(app)
    filter_query: dict[str, Any] = {}
    if search:
        filter_query["category"] = {"$regex": search, "$options": "i"}
    distinct_categories = await recipes.distinct("category", filter_query or None)
    if search:
        pattern = re.compile(search, re.IGNORECASE)
        distinct_categories = [
            category
            for category in distinct_categories
            if isinstance(category, str) and pattern.search(category)
        ]
    else:
        distinct_categories = [
            category for category in distinct_categories if isinstance(category, str)
        ]
    return sorted(distinct_categories)


async def list_recipes(
    app: FastAPI,
    *,
    tags: Optional[Sequence[str]] = None,
    categories: Optional[Sequence[str]] = None,
    name: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[RecipeInDB], int]:
    recipes = get_recipe_collection(app)
    query: dict[str, object] = {}

    if tags:
        query["tags"] = {"$all": list(tags)}
    if categories:
        query["category"] = {"$in": list(categories)}
    if name:
        query["name"] = {"$regex": name, "$options": "i"}

    cursor = (
        recipes.find(query)
        .skip(skip)
        .limit(limit)
        .sort("created_at", -1)
    )
    documents = await cursor.to_list(length=limit)
    total = await recipes.count_documents(query)
    return [serialize_recipe(doc) for doc in documents], total
