"""User-related endpoints."""

from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.models.user import UserInDB, UserPublic
from app.utils.serializers import to_public_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
async def read_current_user(current_user: UserInDB = Depends(get_current_user)) -> UserPublic:
    return to_public_user(current_user)
