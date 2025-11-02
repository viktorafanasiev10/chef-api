"""Pydantic models for recipe resources."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class Ingredient(BaseModel):
    name: str
    unit: Optional[str] = None
    amount: Optional[float] = Field(default=None, ge=0)


class RecipeBase(BaseModel):
    name: str
    description: Optional[str] = None
    ingredients: list[Ingredient] = Field(default_factory=list)
    estimated_time_minutes: Optional[int] = Field(default=None, ge=0)
    text: str
    images: list[str] = Field(default_factory=list)
    video: Optional[str] = None
    link: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    category: str


class RecipeCreate(RecipeBase):
    pass


class RecipeInDB(RecipeBase):
    id: str
    created_at: datetime
    updated_at: datetime


class RecipePublic(RecipeBase):
    id: str
    created_at: datetime
    updated_at: datetime


class RecipeListResponse(BaseModel):
    items: list[RecipePublic]
    total: int
    page: int
    page_size: int


class RecipeLinkRequest(BaseModel):
    url: HttpUrl
    title: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[list[str]] = None
    transcript: Optional[str] = None
