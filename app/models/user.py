"""Pydantic models for user resources."""

from datetime import datetime

from pydantic import BaseModel, EmailStr


class User(BaseModel):
    id: str
    email: EmailStr
    hash: str
    first_name: str
    last_name: str
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    hash: str
    first_name: str
    last_name: str

