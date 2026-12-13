from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

INVOICE_API_ROOT = Path(__file__).resolve().parents[1]
if str(INVOICE_API_ROOT) not in sys.path:
    sys.path.insert(0, str(INVOICE_API_ROOT))

import main
import repository

EXPECTED_APPROVALS = {
    1: "STANDARD",
    2: "STANDARD",
    3: "MANAGER_REVIEW",
    4: "MANAGER_REVIEW",
    5: "MANAGER_REVIEW",
    6: "FINANCE_REVIEW",
    7: "INVALID",
    8: "FINANCE_REVIEW",
    9: "STANDARD",
    10: "MANAGER_REVIEW",
}


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provide a FastAPI TestClient backed by an isolated copy of data/invoices.json."""
    source_json = INVOICE_API_ROOT / "data" / "invoices.json"
    isolated_json = tmp_path / "invoices.json"
    shutil.copy(source_json, isolated_json)
    monkeypatch.setattr(repository, "DATA_FILE", isolated_json)
    return TestClient(main.app)


def test_get_all_invoices_returns_10_rows_with_expected_approvals(
    client: TestClient,
) -> None:
    resp = client.get("/invoices")
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 10

    actual_approvals = {row["id"]: row["approval"] for row in rows}
    assert actual_approvals == EXPECTED_APPROVALS


def test_get_invoice_3_gives_manager_review(client: TestClient) -> None:
    resp = client.get("/invoices/3")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == 3
    assert body["approval"] == "MANAGER_REVIEW"


def test_get_invoice_999_gives_404(client: TestClient) -> None:
    resp = client.get("/invoices/999")
    assert resp.status_code == 404


def test_post_valid_invoice_and_get_shows_manager_review(client: TestClient) -> None:
    create_resp = client.post(
        "/invoices",
        json={"id": 11, "vendor": "Test Co", "amount": 30000},
    )
    assert create_resp.status_code == 200
    created = create_resp.json()
    assert created["id"] == 11
    assert created["vendor"] == "Test Co"
    assert created["amount"] == 30000
    assert created["status"] == "PENDING"

    get_resp = client.get("/invoices/11")
    assert get_resp.status_code == 200
    assert get_resp.json()["approval"] == "MANAGER_REVIEW"


def test_post_non_numeric_amount_gives_422(client: TestClient) -> None:
    resp = client.post(
        "/invoices",
        json={"id": 12, "vendor": "Bad Co", "amount": "abc"},
    )
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert any(
        "amount" in err["loc"] and "valid number" in err["msg"].lower()
        for err in detail
    )


def test_post_negative_amount_gives_422_greater_than_zero(client: TestClient) -> None:
    resp = client.post(
        "/invoices",
        json={"id": 13, "vendor": "Neg Co", "amount": -5},
    )
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert any(
        "amount" in err["loc"] and "greater than 0" in err["msg"].lower()
        for err in detail
    )


def test_delete_invoice_11_gives_200_then_get_gives_404(client: TestClient) -> None:
    client.post(
        "/invoices",
        json={"id": 11, "vendor": "Test Co", "amount": 30000},
    )

    del_resp = client.delete("/invoices/11")
    assert del_resp.status_code == 200

    get_resp = client.get("/invoices/11")
    assert get_resp.status_code == 404


def test_delete_invoice_999_gives_404(client: TestClient) -> None:
    resp = client.delete("/invoices/999")
    assert resp.status_code == 404


def test_put_replaces_invoice_and_recalculates_approval(client: TestClient) -> None:
    resp = client.put(
        "/invoices/1",
        json={
            "id": 999,
            "vendor": "Acme Updated",
            "amount": 150000,
            "status": "PAID",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == 1  # Path ID preserved
    assert body["vendor"] == "Acme Updated"
    assert body["amount"] == 150000
    assert body["status"] == "PAID"
    assert body["approval"] == "FINANCE_REVIEW"

    assert (
        client.put(
            "/invoices/999",
            json={"id": 999, "vendor": "Ghost", "amount": 5000, "status": "PENDING"},
        ).status_code
        == 404
    )


def test_patch_updates_supplied_fields_and_recalculates_approval(
    client: TestClient,
) -> None:
    # Invoice 1 starts as Acme Supplies, amount=5000 (STANDARD), status=PENDING
    resp = client.patch("/invoices/1", json={"amount": 30000})
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == 1
    assert body["vendor"] == "Acme Supplies"  # Unchanged
    assert body["amount"] == 30000
    assert body["status"] == "PENDING"  # Unchanged
    assert body["approval"] == "MANAGER_REVIEW"

    # Invalid negative amount on PATCH -> 422
    assert client.patch("/invoices/1", json={"amount": -10}).status_code == 422

    # Missing ID -> 404
    assert client.patch("/invoices/999", json={"amount": 5000}).status_code == 404
