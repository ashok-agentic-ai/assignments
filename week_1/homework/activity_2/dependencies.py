from __future__ import annotations

import sys
from pathlib import Path

from fastapi import Request

HOMEWORK_ROOT = Path(__file__).resolve().parents[1]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from filestore.storage.csv_repository import CSVRepository

from .schemas.product_dto import ProductRecord
from .services.inventory_service import InventoryService

DEFAULT_CSV_PATH = Path(__file__).resolve().parent / "data" / "inventory.csv"


def create_inventory_repository(
    csv_path: Path = DEFAULT_CSV_PATH,
) -> CSVRepository[ProductRecord]:
    """Create a CSVRepository for inventory (auto-creates CSV only if missing)."""
    return CSVRepository(
        file_path=csv_path,
        model=ProductRecord,
        id_field="product_id",
        unique_fields=["product_name"],
    )


def create_inventory_service(
    csv_path: Path = DEFAULT_CSV_PATH,
) -> InventoryService:
    """Build an InventoryService backed by CSVRepository."""
    repository = create_inventory_repository(csv_path)
    return InventoryService(repository=repository)


def get_inventory_service(request: Request) -> InventoryService:
    """FastAPI dependency returning the app-scoped InventoryService."""
    return request.app.state.inventory_service
