# Activity 2: Inventory & Stock Management API

FastAPI REST service for managing electronics store products and stock levels, separating the **API layer** (`api/`), **business-logic service layer** (`services/`), and **CSV persistence** (reusing `week_1/homework/filestore/storage/csv_repository.py`).

On startup, `data/inventory.csv` (and `.inventory.counter`) is auto-created empty with the exact header row only if it does not already exist, and all data persists across server restarts.

---

## Use Stories Tested and Verified 

- [x] List all products.
- [x] Filter low-stock products.
- [x] Create a valid product.
- [x] Reject duplicate product_name. 
- [x] Reject a product with negative quantity. / 4. quantity must be a non-negative integer.
- [x] Sell 3 units and verify reduced stock.
- [x] Reject a sale above available stock and verify no change.
- [x] Restock 10 units and verify increased stock.
- [x] PUT replaces product details; PATCH changes only price.
- [x] Reject deletion when quantity > 0.
- [x] Allow deletion when quantity = 0.

## Busines Rules Tested and Verified

- [x] product_name and category cannot be empty.
- [x] product_name must be unique (case-insensitive) across inventory rows.
- [x] unit_price must be greater than 0 (allow up to two decimal places).
- [x] quantity must be a non-negative integer.
- [x] reorder_level must be a non-negative integer.
- [x] A product is low stock when quantity <= reorder_level.
- [x] A sale must request a positive integer quantity and may proceed only when sufficient stock exists.
- [x] A restock must add a positive integer quantity; it must not replace the existing quantity.
- [x] DELETE is allowed only when the product's quantity equals 0. Otherwise return 409 Conflict.


---

[Screenshots](postman/outputs.md) of Verified outputs

---

## Project Structure

```text
week_1/homework/activity_2/
├── main.py                              # FastAPI app, startup lifespan, global exception handlers
├── dependencies.py                      # CSVRepository & InventoryService wiring
├── api/
│   └── products_router.py               # 8 HTTP endpoints (thin controllers)
├── schemas/
│   └── product_dto.py                   # Pydantic v2 DTOs & storage model
├── services/
│   ├── inventory_service.py             # Pure stock rules & filtering (no FastAPI imports)
│   └── exceptions.py                    # ConflictRuleError & BusinessRuleError
├── data/                                # Runtime CSV store (auto-created on startup)
├── tests/
│   ├── test_inventory_service.py        # Pure service + CSVRepository unit tests
│   └── test_inventory_api.py            # End-to-end FastAPI TestClient suite
├── postman/
    ├── inventory_stock_api.postman_collection.json
    ├── inventory_stock_api.postman_environment.json
    └── inventory_stock_api_curls.txt

```

---

## Environment Setup

From the repository root (`c:\workspace\testleaf\fde\assignments`):

```powershell
# 1. Create and activate virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r week_1\homework\requirements.txt
```

---

## Run Commands

### 1. Start the FastAPI Server

Run from `week_1\homework`:

```powershell
cd week_1\homework
uvicorn activity_2.main:app --port 8002 --reload
```

- **Base URL:** `http://localhost:8002`
- **Swagger UI:** `http://localhost:8002/docs`
- **ReDoc:** `http://localhost:8002/redoc`

### 2. Run Automated Tests (`pytest`)

Run from the repository root:

```powershell
pytest -v week_1/homework/activity_2/tests/
```

### 3. Test with Postman

- **Collection Runner (automated):** Import `postman/inventory_stock_api.postman_collection.json` and `postman/inventory_stock_api.postman_environment.json`, select **Inventory & Stock API - Local**, and run the collection.
- **Manual one-by-one (cURL import):** Copy any `curl` command from `postman/inventory_stock_api_curls.txt`, click **Import** in Postman, paste, and click **Send**.

---

## Endpoint Summary

| Method | Endpoint | Description | Query Params / Body | Responses |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/products` | List products with optional AND filters | `category` (exact, case-insensitive), `low_stock` (`true`/`false`) | `200 OK`, `422` |
| `GET` | `/products/{product_id}` | Retrieve a single product by ID | — | `200 OK`, `404 Not Found` |
| `POST` | `/products` | Add a new product (server-generated ID) | `product_name`, `category`, `unit_price`, `quantity`, `reorder_level` | `201 Created`, `409 Conflict`, `422` |
| `PUT` | `/products/{product_id}` | Replace all 5 editable fields (preserves ID) | All 5 editable fields mandatory | `200 OK`, `404`, `409`, `422` |
| `PATCH` | `/products/{product_id}` | Partial update of supplied fields only | Any subset of the 5 editable fields | `200 OK`, `404`, `409`, `422` |
| `DELETE` | `/products/{product_id}` | Delete product only when `quantity == 0` | — | `204 No Content`, `409 Conflict`, `404` |
| `POST` | `/products/{product_id}/sell` | Subtract positive `quantity` if stock allows | `{"quantity": 3}` | `200 OK`, `409 Conflict`, `404`, `422` |
| `POST` | `/products/{product_id}/restock` | Increment stock by positive `quantity` | `{"quantity": 10}` | `200 OK`, `404`, `422` |

---

## Business Rules Reference

- **Unique Name:** `product_name` is non-empty and unique (case-insensitive) across all rows (`409 Conflict`).
- **Price & Quantities:** `unit_price > 0` (up to 2 decimal places); `quantity` and `reorder_level` are non-negative integers.
- **Low Stock:** `quantity <= reorder_level` (`low_stock=true` returns low-stock items; `low_stock=false` returns non-low-stock items).
- **Sell:** Positive integer `quantity` only; rejects with `409 Conflict` without modifying CSV if requested > available; returns `total_amount = round(sold_quantity * unit_price, 2)`.
- **Restock:** Positive integer `quantity` only; adds to existing quantity (never overwrites).
- **Conditional Delete:** Allowed only when `quantity == 0` (`409 Conflict` if stock remains); preserves CSV header when empty.
