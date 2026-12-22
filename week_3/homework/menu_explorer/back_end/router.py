from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from model import SavedMeal
from service import MenuService

router = APIRouter(prefix="/menu", tags=["Menu"])


def get_menu_service(request: Request) -> MenuService:
    """FastAPI dependency returning the app-scoped MenuService."""
    return request.app.state.menu_service


@router.get("", response_model=list[SavedMeal], status_code=status.HTTP_200_OK)
def get_menu(service: MenuService = Depends(get_menu_service)) -> list[SavedMeal]:
    """Return all saved meals from the customer's menu."""
    return service.list_menu()


@router.post("", response_model=SavedMeal, status_code=status.HTTP_201_CREATED)
def add_to_menu(
    meal: SavedMeal,
    service: MenuService = Depends(get_menu_service),
) -> SavedMeal:
    """Save a meal to the menu; return 201 Created or 409 Conflict if duplicate."""
    return service.save_meal(meal)


@router.delete("/{meal_id}", status_code=status.HTTP_200_OK)
def remove_from_menu(
    meal_id: str,
    service: MenuService = Depends(get_menu_service),
) -> dict[str, str]:
    """Remove a meal from the menu by meal_id; return 404 if missing."""
    removed_id = service.remove_meal(meal_id)
    return {"deleted": removed_id}
