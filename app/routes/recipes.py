"""Recipe-related endpoints."""

from fastapi import APIRouter

from app.models.recipe import Recipe

router = APIRouter()


@router.post("/recipes")
def create_recipe(recipe: Recipe) -> dict[str, object]:
    # In a real app, save to DB here.
    return {"message": "recipe created", "data": recipe}
