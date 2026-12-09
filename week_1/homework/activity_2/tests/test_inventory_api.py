from __future__ import annotations

import csv
import sys
from pathlib import Path

from fastapi.testclient import TestClient

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
if str(HOMEWORK_ROOT) not in sys.path:
    sys.path.insert(0, str(HOMEWORK_ROOT))

from activity_2.main import create_app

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


# ---------------------------------------------------------------------------
# Startup Auto-Create & Persistence Across Restarts
# ---------------------------------------------------------------------------


def test_startup_creates_empty_csv_and_persists_across_restarts(tmp_path: Path) -> None:
    csv_path = tmp_path / "data" / "inventory.csv"
    assert not csv_path.exists()

    with TestClient(create_app(csv_path)) as client:
        assert csv_path.exists()
        assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]
        assert client.get("/products").json() == []

        resp = client.post(
            "/products",
            json={
                "product_name": "Webcam",
                "category": "Accessories",
                "unit_price": 2200,
                "quantity": 10,
                "reorder_level": 3,
            },
        )
        assert resp.status_code == 201
        assert resp.json()["product_id"] == 1

    # Simulated server restart
    with TestClient(create_app(csv_path)) as restarted:
        products = restarted.get("/products").json()
        assert len(products) == 1
        assert products[0]["product_name"] == "Webcam"

        second = restarted.post(
            "/products",
            json={
                "product_name": "Mouse",
                "category": "Accessories",
                "unit_price": 450,
                "quantity": 4,
                "reorder_level": 5,
            },
        )
        assert second.status_code == 201
        assert second.json()["product_id"] == 2


# ---------------------------------------------------------------------------
# Create, Validation, Duplicate Prevention, List & Low-Stock Filters
# ---------------------------------------------------------------------------


def test_create_validation_duplicates_and_filters(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    with TestClient(create_app(csv_path)) as client:
        p1 = client.post(
            "/products",
            json={
                "product_name": "Keyboard",
                "category": "Accessories",
                "unit_price": 800,
                "quantity": 15,
                "reorder_level": 5,
            },
        )
        assert p1.status_code == 201

        p2 = client.post(
            "/products",
            json={
                "product_name": "Mouse",
                "category": "Accessories",
                "unit_price": 450.5,
                "quantity": 4,
                "reorder_level": 5,
            },
        )
        assert p2.status_code == 201

        p3 = client.post(
            "/products",
            json={
                "product_name": "Monitor",
                "category": "Displays",
                "unit_price": 9500,
                "quantity": 2,
                "reorder_level": 2,
            },
        )
        assert p3.status_code == 201

        # Reject duplicate product_name (case-insensitive) -> 409
        dup = client.post(
            "/products",
            json={
                "product_name": "KEYBOARD",
                "category": "Accessories",
                "unit_price": 900,
                "quantity": 5,
                "reorder_level": 2,
            },
        )
        assert dup.status_code == 409

        # Reject negative quantity -> 422
        neg_qty = client.post(
            "/products",
            json={
                "product_name": "Speaker",
                "category": "Audio",
                "unit_price": 1500,
                "quantity": -2,
                "reorder_level": 3,
            },
        )
        assert neg_qty.status_code == 422

        # Reject unit_price <= 0 or >2 decimal places -> 422
        assert (
            client.post(
                "/products",
                json={
                    "product_name": "ZeroPrice",
                    "category": "Audio",
                    "unit_price": 0,
                    "quantity": 1,
                    "reorder_level": 1,
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/products",
                json={
                    "product_name": "TooManyDecimals",
                    "category": "Audio",
                    "unit_price": 99.999,
                    "quantity": 1,
                    "reorder_level": 1,
                },
            ).status_code
            == 422
        )

        # List all products
        all_products = client.get("/products")
        assert all_products.status_code == 200
        assert len(all_products.json()) == 3

        # Filter low_stock=true (quantity <= reorder_level -> Mouse, Monitor)
        low = client.get("/products?low_stock=true")
        assert low.status_code == 200
        assert {p["product_name"] for p in low.json()} == {"Mouse", "Monitor"}

        # Filter low_stock=false (Keyboard only)
        not_low = client.get("/products?low_stock=false")
        assert not_low.status_code == 200
        assert [p["product_name"] for p in not_low.json()] == ["Keyboard"]

        # Combined category (case-insensitive) + low_stock
        acc_low = client.get("/products?category=accessories&low_stock=true")
        assert acc_low.status_code == 200
        assert [p["product_name"] for p in acc_low.json()] == ["Mouse"]

        # GET by ID: 200 & 404
        assert client.get("/products/1").status_code == 200
        assert client.get("/products/9999").status_code == 404


# ---------------------------------------------------------------------------
# Sell, Restock, PUT vs PATCH, and Conditional Delete
# ---------------------------------------------------------------------------


def test_sell_restock_put_patch_and_conditional_delete(tmp_path: Path) -> None:
    csv_path = tmp_path / "inventory.csv"
    with TestClient(create_app(csv_path)) as client:
        webcam = client.post(
            "/products",
            json={
                "product_name": "Webcam",
                "category": "Accessories",
                "unit_price": 2200,
                "quantity": 10,
                "reorder_level": 3,
            },
        ).json()
        pid = webcam["product_id"]

        # Sell 3 units -> remaining 7, total_amount 6600.0
        sold = client.post(f"/products/{pid}/sell", json={"quantity": 3})
        assert sold.status_code == 200
        assert sold.json() == {
            "product_id": pid,
            "sold_quantity": 3,
            "remaining_quantity": 7,
            "total_amount": 6600.0,
        }

        # Reject sale above available stock -> 409 and CSV unchanged
        before_csv = csv_path.read_text(encoding="utf-8")
        oversell = client.post(f"/products/{pid}/sell", json={"quantity": 8})
        assert oversell.status_code == 409
        assert csv_path.read_text(encoding="utf-8") == before_csv

        # Restock 10 units -> 7 + 10 = 17
        restocked = client.post(f"/products/{pid}/restock", json={"quantity": 10})
        assert restocked.status_code == 200
        assert restocked.json() == {
            "product_id": pid,
            "added_quantity": 10,
            "new_quantity": 17,
        }

        # PUT replaces all product details (missing fields -> 422)
        assert (
            client.put(f"/products/{pid}", json={"unit_price": 2400}).status_code == 422
        )
        replaced = client.put(
            f"/products/{pid}",
            json={
                "product_name": "HD Webcam",
                "category": "Video",
                "unit_price": 2500,
                "quantity": 5,
                "reorder_level": 2,
            },
        )
        assert replaced.status_code == 200
        assert replaced.json() == {
            "product_id": pid,
            "product_name": "HD Webcam",
            "category": "Video",
            "unit_price": 2500.0,
            "quantity": 5,
            "reorder_level": 2,
        }

        # PATCH changes only unit_price
        patched = client.patch(f"/products/{pid}", json={"unit_price": 2400})
        assert patched.status_code == 200
        assert patched.json() == {
            "product_id": pid,
            "product_name": "HD Webcam",
            "category": "Video",
            "unit_price": 2400.0,
            "quantity": 5,
            "reorder_level": 2,
        }

        # Reject deletion when quantity > 0 -> 409
        assert client.delete(f"/products/{pid}").status_code == 409

        # Sell remaining 5 units -> quantity == 0 -> delete succeeds (204)
        assert client.post(f"/products/{pid}/sell", json={"quantity": 5}).status_code == 200
        deleted = client.delete(f"/products/{pid}")
        assert deleted.status_code == 204
        assert deleted.text == ""
        assert _read_csv_rows(csv_path) == [EXPECTED_HEADER]

        # Deleting missing product -> 404
        assert client.delete(f"/products/{pid}").status_code == 404
