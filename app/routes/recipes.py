"""Recipe-related endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.core.dependencies import get_current_user
from app.models.recipe import (
    RecipeCreate,
    RecipeLinkRequest,
    RecipeListResponse,
    RecipePublic,
)
from app.services.recipe_service import (
    create_recipe,
    get_recipe_by_id,
    list_unique_categories,
    list_unique_tags,
    list_recipes,
)
from app.services.gemini_service import extract_recipe_from_youtube
from app.utils.serializers import to_public_recipe

router = APIRouter(
    prefix="/recipes", tags=["recipes"], dependencies=[Depends(get_current_user)]
)


@router.post("", response_model=RecipePublic, status_code=status.HTTP_201_CREATED)
async def create_recipe_endpoint(
    recipe: RecipeCreate, request: Request
) -> RecipePublic:
    created = await create_recipe(request.app, recipe)
    return to_public_recipe(created)


@router.post("/from-link", response_model=RecipePublic, status_code=status.HTTP_201_CREATED)
async def create_recipe_from_link(
    payload: RecipeLinkRequest, request: Request
) -> RecipePublic:
    recipe_data = await extract_recipe_from_youtube(payload)
    created = await create_recipe(request.app, recipe_data)
    return to_public_recipe(created)


@router.get("", response_model=RecipeListResponse)
async def list_recipes_endpoint(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    tags: Optional[List[str]] = Query(None),
    categories: Optional[List[str]] = Query(None),
    name: Optional[str] = Query(None, description="Case-insensitive match on recipe name"),
) -> RecipeListResponse:
    skip = (page - 1) * page_size
    recipes, total = await list_recipes(
        request.app,
        tags=tags,
        categories=categories,
        name=name,
        skip=skip,
        limit=page_size,
    )
    return RecipeListResponse(
        items=[to_public_recipe(recipe) for recipe in recipes],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/tags", response_model=List[str])
async def list_recipe_tags(
    request: Request, search: Optional[str] = Query(None, alias="q")
) -> list[str]:
    return await list_unique_tags(request.app, search=search)


@router.get("/categories", response_model=List[str])
async def list_recipe_categories(
    request: Request, search: Optional[str] = Query(None, alias="q")
) -> list[str]:
    return await list_unique_categories(request.app, search=search)


@router.get("/{recipe_id}", response_model=RecipePublic)
async def get_recipe_endpoint(recipe_id: str, request: Request) -> RecipePublic:
    recipe = await get_recipe_by_id(request.app, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")
    return to_public_recipe(recipe)
