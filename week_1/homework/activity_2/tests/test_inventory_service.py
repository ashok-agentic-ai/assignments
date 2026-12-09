from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from activity_2.dependencies import create_inventory_service
from activity_2.schemas.product_dto import (
    ProductCreate,
    ProductPatch,
    ProductReplace,
    StockAdjustmentRequest,
)
from activity_2.services.exceptions import ConflictRuleError
from filestore.storage.exceptions import DuplicateRecordError, RecordNotFoundError

EXPECTED_HEADER = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "quantity",
    "reorder_level",
]


def _read_csv_rows(csv_path: Path) -> list[list[str]]:
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_service_startup_and_restart_persistence(tmp_path: Path) -> None:
    csv_path = tmp_path / "data" / "inventory.csv"
    service = create_inventory_service(csv_path)

    assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]
    assert service.list_products() == []

    created = service.create_product(
        ProductCreate(
            product_name="Keyboard",
            category="Accessories",
            unit_price=800,
            quantity=15,
            reorder_level=5,
        )
    )
    assert created.product_id == 1

    restarted = create_inventory_service(csv_path)
    assert len(restarted.list_products()) == 1
    second = restarted.create_product(
        ProductCreate(
            product_name="Mouse",
            category="Accessories",
            unit_price=450.5,
            quantity=4,
            reorder_level=5,
        )
    )
    assert second.product_id == 2


def test_service_filters_category_and_low_stock(tmp_path: Path) -> None:
    service = create_inventory_service(tmp_path / "inventory.csv")
    service.create_product(
        ProductCreate(
            product_name="Keyboard",
            category="Accessories",
            unit_price=800,
            quantity=15,
            reorder_level=5,
        )
    )
    service.create_product(
        ProductCreate(
            product_name="Mouse",
            category="Accessories",
            unit_price=450,
            quantity=4,
            reorder_level=5,
        )
    )
    service.create_product(
        ProductCreate(
            product_name="Monitor",
            category="Displays",
            unit_price=9500,
            quantity=2,
            reorder_level=2,
        )
    )

    low = service.list_products(low_stock=True)
    assert {p.product_name for p in low} == {"Mouse", "Monitor"}

    healthy = service.list_products(low_stock=False)
    assert [p.product_name for p in healthy] == ["Keyboard"]

    acc_low = service.list_products(category="accessories", low_stock=True)
    assert [p.product_name for p in acc_low] == ["Mouse"]


def test_service_validation_duplicates_sell_restock_put_patch_delete(
    tmp_path: Path,
) -> None:
    csv_path = tmp_path / "inventory.csv"
    service = create_inventory_service(csv_path)

    webcam = service.create_product(
        ProductCreate(
            product_name="Webcam",
            category="Accessories",
            unit_price=2200.25,
            quantity=10,
            reorder_level=3,
        )
    )

    # Duplicate product_name (case-insensitive)
    with pytest.raises(DuplicateRecordError):
        service.create_product(
            ProductCreate(
                product_name="WEBCAM",
                category="Accessories",
                unit_price=2200,
                quantity=5,
                reorder_level=2,
            )
        )

    # Invalid unit_price (>2 decimals, <=0, bool) & negative quantity
    with pytest.raises(ValidationError):
        ProductCreate(
            product_name="BadPrice",
            category="Accessories",
            unit_price=12.345,
            quantity=5,
            reorder_level=1,
        )
    with pytest.raises(ValidationError):
        ProductCreate(
            product_name="NegQty",
            category="Accessories",
            unit_price=100,
            quantity=-1,
            reorder_level=1,
        )
    with pytest.raises(ValidationError):
        StockAdjustmentRequest(quantity=0)

    # Sell 3 units
    sale = service.sell_product(webcam.product_id, 3)
    assert sale.sold_quantity == 3
    assert sale.remaining_quantity == 7
    assert sale.total_amount == 6600.75

    # Reject sale above available stock without mutating CSV
    before_csv = csv_path.read_text(encoding="utf-8")
    with pytest.raises(ConflictRuleError):
        service.sell_product(webcam.product_id, 8)
    assert csv_path.read_text(encoding="utf-8") == before_csv

    # Restock 10 units (increment, not replace)
    restock = service.restock_product(webcam.product_id, 10)
    assert restock.added_quantity == 10
    assert restock.new_quantity == 17

    # PUT replaces all fields
    replaced = service.replace_product(
        webcam.product_id,
        ProductReplace(
            product_name="HD Webcam",
            category="Video",
            unit_price=2500,
            quantity=5,
            reorder_level=2,
        ),
    )
    assert replaced.product_id == webcam.product_id
    assert replaced.product_name == "HD Webcam"
    assert replaced.quantity == 5

    # PATCH updates only unit_price
    patched = service.patch_product(
        webcam.product_id, ProductPatch(unit_price=2400)
    )
    assert patched.unit_price == 2400.0
    assert patched.product_name == "HD Webcam"
    assert patched.quantity == 5

    # Reject delete when quantity > 0
    with pytest.raises(ConflictRuleError):
        service.delete_product(webcam.product_id)

    # Sell remaining 5 units -> quantity == 0 -> delete succeeds & header preserved
    service.sell_product(webcam.product_id, 5)
    deleted = service.delete_product(webcam.product_id)
    assert deleted.product_id == webcam.product_id
    assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]

    with pytest.raises(RecordNotFoundError):
        service.get_product(webcam.product_id)
