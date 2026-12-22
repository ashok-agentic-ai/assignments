from __future__ import annotations

from typing import Any, Protocol

from model import SavedMeal


class MenuServiceError(Exception):
    """Base domain exception for menu service operations."""


class DuplicateMealError(MenuServiceError):
    """Raised when saving a meal that is already on the menu (409)."""


class MealNotFoundError(MenuServiceError):
    """Raised when deleting or fetching a meal that does not exist (404)."""


class MenuRepositoryProtocol(Protocol):
    """Persistence contract injected into MenuService."""

    def get_all_meals(self) -> list[dict[str, Any]]: ...
    def get_meal(self, meal_id: str) -> dict[str, Any] | None: ...
    def add_meal(self, meal: dict[str, Any]) -> dict[str, Any]: ...
    def delete_meal(self, meal_id: str) -> bool: ...


class MenuService:
    """Pure business logic for managing saved menu items (zero FastAPI/SQL)."""

    def __init__(self, repository: MenuRepositoryProtocol) -> None:
        self.repository = repository

    def list_menu(self) -> list[SavedMeal]:
        rows = self.repository.get_all_meals()
        return [SavedMeal.model_validate(row) for row in rows]

    def save_meal(self, meal: SavedMeal) -> SavedMeal:
        if self.repository.get_meal(meal.meal_id) is not None:
            raise DuplicateMealError(
                f"Meal '{meal.name}' (id={meal.meal_id}) is already on your menu."
            )
        saved = self.repository.add_meal(meal.model_dump())
        return SavedMeal.model_validate(saved)

    def remove_meal(self, meal_id: str) -> str:
        deleted = self.repository.delete_meal(meal_id)
        if not deleted:
            raise MealNotFoundError(f"Meal with meal_id={meal_id!r} not found.")
        return meal_id
