"""MongoDB client management and collection helpers."""

from __future__ import annotations

import os
from typing import Optional

from fastapi import FastAPI
from motor.motor_asyncio import (
    AsyncIOMotorClient,
    AsyncIOMotorCollection,
    AsyncIOMotorDatabase,
)
from pymongo import IndexModel

MONGODB_URI = os.getenv(
    "MONGODB_URI", "mongodb://root:example@localhost:27018/?authSource=admin"
)
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "chef")
MONGODB_USER_COLLECTION = os.getenv("MONGODB_USER_COLLECTION", "users")
MONGODB_RECIPE_COLLECTION = os.getenv("MONGODB_RECIPE_COLLECTION", "recipes")

RECIPE_INDEXES = [
    IndexModel("category", name="recipe_category_idx"),
    IndexModel("tags", name="recipe_tags_idx"),
]


async def connect_to_mongodb(app: FastAPI) -> None:
    """Initialise and cache the MongoDB client on application startup."""
    app.state.mongo_client = AsyncIOMotorClient(MONGODB_URI)
    app.state.mongo_db = app.state.mongo_client[MONGODB_DATABASE]
    await ensure_recipe_indexes(app)


async def close_mongodb_connection(app: FastAPI) -> None:
    """Close the MongoDB client during application shutdown."""
    client: Optional[AsyncIOMotorClient] = getattr(app.state, "mongo_client", None)
    if client is not None:
        client.close()


def get_database(app: FastAPI) -> AsyncIOMotorDatabase:
    """Return the active MongoDB database instance from application state."""
    database = getattr(app.state, "mongo_db", None)
    if database is None:
        raise RuntimeError("MongoDB connection is not initialised")
    return database


def get_user_collection(app: FastAPI) -> AsyncIOMotorCollection:
    """Retrieve the user collection handle from the database."""
    return get_database(app)[MONGODB_USER_COLLECTION]


def get_recipe_collection(app: FastAPI) -> AsyncIOMotorCollection:
    """Retrieve the recipe collection handle from the database."""
    return get_database(app)[MONGODB_RECIPE_COLLECTION]


async def ensure_recipe_indexes(app: FastAPI) -> None:
    """Create indexes used by recipe queries if they do not already exist."""
    recipes = get_recipe_collection(app)
    await recipes.create_indexes(RECIPE_INDEXES)
