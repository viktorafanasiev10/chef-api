"""API route definitions grouped by domain."""

from fastapi import APIRouter

from .auth import router as auth_router
from .health import router as health_router
from .recipes import router as recipes_router
from .users import router as users_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(health_router)
api_router.include_router(recipes_router)
api_router.include_router(users_router)

__all__ = ["api_router"]
