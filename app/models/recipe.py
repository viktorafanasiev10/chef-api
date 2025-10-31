"""Pydantic models for recipe resources."""

from pydantic import BaseModel


class Recipe(BaseModel):
    name: str
    servings: int
    vegetarian: bool = False

