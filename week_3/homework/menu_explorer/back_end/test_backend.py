from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from main import create_app
from model import SavedMeal
from service import DuplicateMealError, MealNotFoundError, MenuService


class InMemoryMenuRepository:
    """In-memory implementation of MenuRepositoryProtocol for isolated tests."""

    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}

    def get_all_meals(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._items.values()]

    def get_meal(self, meal_id: str) -> dict[str, Any] | None:
        item = self._items.get(meal_id)
        return dict(item) if item is not None else None

    def add_meal(self, meal: dict[str, Any]) -> dict[str, Any]:
        self._items[meal["meal_id"]] = dict(meal)
        return dict(meal)

    def delete_meal(self, meal_id: str) -> bool:
        return self._items.pop(meal_id, None) is not None


SAMPLE_MEAL = {
    "meal_id": "52795",
    "name": "Chicken Handi",
    "category": "Chicken",
    "area": "India",
    "thumbnail": "https://www.themealdb.com/images/media/meals/wyxwsp1486979827.jpg",
    "ingredients": ["3 cloves Garlic", "1.2 kg Chicken", "2 finely chopped Onion"],
}


def test_menu_service_crud_and_errors() -> None:
    repo = InMemoryMenuRepository()
    service = MenuService(repo)

    assert service.list_menu() == []

    saved = service.save_meal(SavedMeal(**SAMPLE_MEAL))
    assert saved.meal_id == "52795"
    assert len(service.list_menu()) == 1

    with pytest.raises(DuplicateMealError):
        service.save_meal(SavedMeal(**SAMPLE_MEAL))

    assert service.remove_meal("52795") == "52795"
    assert service.list_menu() == []

    with pytest.raises(MealNotFoundError):
        service.remove_meal("52795")


def test_menu_api_endpoints_201_409_200_404() -> None:
    repo = InMemoryMenuRepository()
    app = create_app(repository=repo, initialize_db=False)

    with TestClient(app) as client:
        assert client.get("/menu").status_code == 200
        assert client.get("/menu").json() == []

        created = client.post("/menu", json=SAMPLE_MEAL)
        assert created.status_code == 201
        assert created.json()["meal_id"] == "52795"

        duplicate = client.post("/menu", json=SAMPLE_MEAL)
        assert duplicate.status_code == 409

        listed = client.get("/menu")
        assert listed.status_code == 200
        assert len(listed.json()) == 1

        deleted = client.delete("/menu/52795")
        assert deleted.status_code == 200
        assert deleted.json() == {"deleted": "52795"}

        missing = client.delete("/menu/52795")
        assert missing.status_code == 404
