"""User-related endpoints."""

from fastapi import APIRouter, Request

from app.models.user import User, UserCreate
from app.services.user_service import create_user

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=User)
async def create_user_endpoint(user: UserCreate, request: Request) -> User:
    return await create_user(request.app, user)

