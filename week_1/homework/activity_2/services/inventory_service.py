from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from filestore.storage.csv_repository import CSVRepository
from filestore.storage.exceptions import RecordNotFoundError

from ..schemas.product_dto import (
    ProductCreate,
    ProductPatch,
    ProductRecord,
    ProductReplace,
    RestockResponse,
    SellResponse,
)
from .exceptions import ConflictRuleError


class InventoryService:
    """Pure business-logic service for Inventory & Stock Management."""

    def __init__(self, repository: CSVRepository[ProductRecord]) -> None:
        self.repository = repository

    @staticmethod
    def is_low_stock(product: ProductRecord) -> bool:
        """Rule 6: A product is low stock when quantity <= reorder_level."""
        return product.quantity <= product.reorder_level

    def list_products(
        self,
        category: str | None = None,
        low_stock: bool | None = None,
    ) -> list[ProductRecord]:
        """Return all products matching optional category and low_stock filters (AND logic)."""
        records = self.repository.get_all()

        if category is not None and category.strip():
            target_category = category.strip().lower()
            records = [
                r for r in records if r.category.lower() == target_category
            ]

        if low_stock is True:
            records = [r for r in records if self.is_low_stock(r)]
        elif low_stock is False:
            records = [r for r in records if not self.is_low_stock(r)]

        return records

    def get_product(self, product_id: int) -> ProductRecord:
        """Return a single product by ID or raise RecordNotFoundError."""
        record = self.repository.get_by_id(product_id)
        if record is None:
            raise RecordNotFoundError(
                f"Product with product_id={product_id} not found."
            )
        return record

    def create_product(self, payload: ProductCreate) -> ProductRecord:
        """Create a new product with server-generated ID and unique product_name."""
        return self.repository.create(payload.model_dump())

    def replace_product(
        self, product_id: int, payload: ProductReplace
    ) -> ProductRecord:
        """Full replacement (PUT) preserving product_id."""
        self.get_product(product_id)
        return self.repository.update(product_id, payload.model_dump())

    def patch_product(
        self, product_id: int, payload: ProductPatch
    ) -> ProductRecord:
        """Partial update (PATCH) modifying only supplied fields."""
        existing = self.get_product(product_id)
        updates: dict[str, Any] = payload.model_dump(exclude_unset=True)
        if not updates:
            return existing
        return self.repository.update(product_id, updates)

    def delete_product(self, product_id: int) -> ProductRecord:
        """Rule 9: Delete only when quantity == 0; otherwise raise 409 ConflictRuleError."""
        existing = self.get_product(product_id)
        if existing.quantity != 0:
            raise ConflictRuleError(
                f"Cannot delete product {product_id} while stock remains "
                f"(current quantity={existing.quantity})."
            )
        return self.repository.delete(product_id)

    def sell_product(self, product_id: int, quantity: int) -> SellResponse:
        """Rule 7: Subtract positive quantity if sufficient stock exists; else 409."""
        existing = self.get_product(product_id)
        if quantity > existing.quantity:
            raise ConflictRuleError(
                f"Insufficient stock for product {product_id}: "
                f"requested={quantity}, available={existing.quantity}."
            )

        remaining_quantity = existing.quantity - quantity
        updated = self.repository.update(
            product_id, {"quantity": remaining_quantity}
        )
        total_amount = round(quantity * updated.unit_price, 2)
        return SellResponse(
            product_id=updated.product_id,
            sold_quantity=quantity,
            remaining_quantity=updated.quantity,
            total_amount=total_amount,
        )

    def restock_product(self, product_id: int, quantity: int) -> RestockResponse:
        """Rule 8: Increment stock by positive quantity (never replace)."""
        existing = self.get_product(product_id)
        new_quantity = existing.quantity + quantity
        updated = self.repository.update(product_id, {"quantity": new_quantity})
        return RestockResponse(
            product_id=updated.product_id,
            added_quantity=quantity,
            new_quantity=updated.quantity,
        )
