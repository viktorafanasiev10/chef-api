"""Authentication endpoints."""

from fastapi import APIRouter, Request, status

from app.core.security import create_access_token
from app.models.user import Token, UserCreate, UserLogin
from app.services.user_service import authenticate_user, create_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, request: Request) -> Token:
    created_user = await create_user(request.app, user)
    token = create_access_token(created_user.id)
    return Token(access_token=token)


@router.post("/login", response_model=Token)
async def login(request: Request, credentials: UserLogin) -> Token:
    user = await authenticate_user(request.app, credentials)
    token = create_access_token(user.id)
    return Token(access_token=token)
