# Antigravity Agentic Instructions — Activity 2: Inventory & Stock Management API

> **Target Folder:** `week_1/homework/activity_2/`
> **Shared Persistence Module:** `week_1/homework/filestore/storage/csv_repository.py` (`CSVRepository`, `RecordNotFoundError`, `DuplicateRecordError`)
> **Reference Pattern:** Mirror the layered architecture established in `week_1/homework/activity_1/`.

---

## 1. Objective

Build a type-safe **FastAPI** backend for an electronics store's **Inventory & Stock Management** system with strict separation between:
1. **API Layer (`api/`)** — HTTP routing, query/path parsing, status codes, and response serialization only (zero business logic).
2. **Service Layer (`services/`)** — Pure Python business rules, stock calculations, filtering, and conditional deletion (zero FastAPI imports).
3. **Persistence Layer (`filestore/storage/csv_repository.py`)** — Reused generic `CSVRepository[ProductRecord]` providing atomic writes, durable collision-free IDs (`.inventory.counter`), header preservation, and case-insensitive unique constraints.

---

## 2. Target Directory Structure

```text
week_1/homework/activity_2/
├── __init__.py
├── main.py                              # FastAPI app factory, lifespan startup, exception handlers
├── dependencies.py                      # CSVRepository & InventoryService factory + FastAPI Depends()
├── api/
│   ├── __init__.py
│   └── products_router.py               # 8 HTTP endpoints (thin controllers)
├── schemas/
│   ├── __init__.py
│   └── product_dto.py                   # Pydantic v2 models (Record, Create, Replace, Patch, Stock, Responses)
├── services/
│   ├── __init__.py
│   ├── exceptions.py                    # ConflictRuleError, BusinessRuleError
│   └── inventory_service.py             # Pure business logic & stock operations
├── data/                                # Runtime CSV store (auto-created empty on startup; persisted across restarts)
├── tests/
│   └── test_inventory_api.py            # Pytest + FastAPI TestClient end-to-end suite
├── postman/
│   ├── inventory_stock_api.postman_collection.json
│   ├── inventory_stock_api.postman_environment.json
│   └── inventory_stock_api_curls.txt    # Concrete cURL commands ready for Postman Import
└── README.md                            # Setup, run commands, endpoint summary
```

---

## 3. Persistence & Startup Rules

1. Import `CSVRepository`, `RecordNotFoundError`, and `DuplicateRecordError` from `filestore.storage` (add `week_1/homework` to `sys.path` if needed). Do **not** duplicate CSV read/write code.
2. Target CSV path: `week_1/homework/activity_2/data/inventory.csv`.
3. **Exact CSV header order:**
   `product_id,product_name,category,unit_price,quantity,reorder_level`
4. **Startup initialization:** Initialize `CSVRepository(file_path=csv_path, model=ProductRecord, id_field="product_id", unique_fields=["product_name"])` inside FastAPI's `lifespan` context manager.
   - If `inventory.csv` does not exist, auto-create it empty with the exact header row and `.inventory.counter` set to `0`.
   - If `inventory.csv` already exists, preserve all rows and counter state across server restarts.

---

## 4. Schema & DTO Specifications (`schemas/product_dto.py`)

Use **Pydantic v2** with `ConfigDict(str_strip_whitespace=True, extra="forbid")` on all input/record models.

### Validation Helper
- `validate_unit_price(value: float) -> float`:
  - Reject `bool` values (`isinstance(value, bool)`).
  - Must be `> 0`.
  - Allow up to **2 decimal places** (`Decimal(str(value)).as_tuple().exponent >= -2`).

### Models
1. **`ProductRecord`** (storage model for `CSVRepository` — exact field order):
   - `product_id: int = Field(gt=0)`
   - `product_name: str = Field(min_length=1)`
   - `category: str = Field(min_length=1)`
   - `unit_price: float = Field(gt=0)` (with 2-decimal-place validator)
   - `quantity: int = Field(ge=0)`
   - `reorder_level: int = Field(ge=0)`
2. **`ProductCreate`** (`POST /products`):
   - `product_name: str = Field(min_length=1)`
   - `category: str = Field(min_length=1)`
   - `unit_price: float = Field(gt=0)` (reject `bool`, max 2 decimals)
   - `quantity: StrictInt = Field(ge=0)`
   - `reorder_level: StrictInt = Field(ge=0)`
3. **`ProductReplace`** (`PUT /products/{product_id}`):
   - Same 5 mandatory fields as `ProductCreate` (`product_id` is taken from path and preserved).
4. **`ProductPatch`** (`PATCH /products/{product_id}`):
   - All 5 fields optional (`default=None`).
   - Add `@model_validator(mode="after")` rejecting explicit `null` for any field present in `self.model_fields_set`.
5. **`StockAdjustmentRequest`** (`POST /sell` and `POST /restock`):
   - `quantity: StrictInt = Field(gt=0)` (must be a positive integer).
6. **Response Models** (`ConfigDict(from_attributes=True)`):
   - `ProductResponse`: `product_id`, `product_name`, `category`, `unit_price`, `quantity`, `reorder_level`.
   - `SellResponse`: `product_id`, `sold_quantity`, `remaining_quantity`, `total_amount` (`round(sold_quantity * unit_price, 2)`).
   - `RestockResponse`: `product_id`, `added_quantity`, `new_quantity`.

---

## 5. Service Layer Specification (`services/inventory_service.py`)

Must contain **no FastAPI imports**. Define `ConflictRuleError(Exception)` in `services/exceptions.py` for `409 Conflict` business rule violations (insufficient stock on sell, non-zero stock on delete).

| Method | Business Logic |
| :--- | :--- |
| `list_products(category=None, low_stock=None)` | Fetch all via `repo.get_all()`. Filter by `category` (exact match, case-insensitive) and `low_stock` (`True` → `quantity <= reorder_level`; `False` → `quantity > reorder_level`) using **AND** logic. |
| `get_product(product_id)` | Fetch via `repo.get_by_id(product_id)`; raise `RecordNotFoundError` if `None`. |
| `create_product(payload)` | Delegate to `repo.create(payload.model_dump())` (server-generated ID, case-insensitive unique `product_name` → `DuplicateRecordError`). |
| `replace_product(product_id, payload)` | Verify exists (`get_product`), then `repo.update(product_id, payload.model_dump())` (preserves `product_id`, checks unique `product_name` excluding self). |
| `patch_product(product_id, payload)` | Verify exists (`get_product`), extract `updates = payload.model_dump(exclude_unset=True)`. If empty, return existing; else `repo.update(product_id, updates)`. |
| `delete_product(product_id)` | Verify exists (`get_product`). If `product.quantity != 0`, raise `ConflictRuleError` (`409`). Otherwise call `repo.delete(product_id)` (preserves CSV header). |
| `sell_product(product_id, quantity)` | Verify exists (`get_product`). If `quantity > product.quantity`, raise `ConflictRuleError` (`409`) without modifying CSV. Otherwise compute `remaining = product.quantity - quantity`, persist via `repo.update(product_id, {"quantity": remaining})`, and return `SellResponse` with `total_amount = round(quantity * product.unit_price, 2)`. |
| `restock_product(product_id, quantity)` | Verify exists (`get_product`). Compute `new_quantity = product.quantity + quantity` (increment, never replace), persist via `repo.update(product_id, {"quantity": new_quantity})`, and return `RestockResponse`. |

---

## 6. API Contract & Exception Mapping (`api/products_router.py` & `main.py`)

### Global Exception Handlers (`main.py`)
- `RecordNotFoundError` → `404 Not Found`
- `DuplicateRecordError` → `409 Conflict`
- `ConflictRuleError` → `409 Conflict`
- `BusinessRuleError` → `400 Bad Request`
- `pydantic.ValidationError` → `422 Unprocessable Entity`

### Endpoints (`prefix="/products"`)

| # | Method & Path | Success | Errors |
| :- | :--- | :--- | :--- |
| 1 | `GET /products` (`?category=&low_stock=`) | `200 OK` | `422` |
| 2 | `GET /products/{product_id}` | `200 OK` | `404` |
| 3 | `POST /products` | `201 Created` | `409`, `422` |
| 4 | `PUT /products/{product_id}` | `200 OK` | `404`, `409`, `422` |
| 5 | `PATCH /products/{product_id}` | `200 OK` | `404`, `409`, `422` |
| 6 | `DELETE /products/{product_id}` | `204 No Content` | `404`, `409` |
| 7 | `POST /products/{product_id}/sell` | `200 OK` | `404`, `409`, `422` |
| 8 | `POST /products/{product_id}/restock` | `200 OK` | `404`, `422` |

---

## 7. Step-by-Step Execution Plan for Agentic Implementation

1. **Scaffold package**: Create `__init__.py` files and folder structure under `week_1/homework/activity_2/`.
2. **Implement schemas**: Write `schemas/product_dto.py` enforcing all field constraints (`unit_price > 0` up to 2 decimals, `StrictInt` non-negative `quantity`/`reorder_level`, positive `StockAdjustmentRequest`).
3. **Implement service layer**: Write `services/exceptions.py` and `services/inventory_service.py` with zero FastAPI imports.
4. **Implement API layer**: Write `dependencies.py`, `api/products_router.py`, and `main.py` with `create_app(csv_path)` factory and lifespan startup.
5. **Write pytest suite**: Write `tests/test_inventory_api.py` covering all 11 mandatory test scenarios, startup persistence across restarts, exact CSV header preservation, and atomic non-mutation on `409`/`422` failures.
6. **Generate Postman + cURL artifacts**:
   - `postman/inventory_stock_api.postman_collection.json` (Collection v2.1 with `pm.test(...)` assertions and cleanup for repeatable runs).
   - `postman/inventory_stock_api.postman_environment.json` (`base_url = http://localhost:8002` or `8001`).
   - `postman/inventory_stock_api_curls.txt` (all scenarios with concrete values ready for Postman Import → Send).
7. **Write `README.md`**: Document setup, `uvicorn activity_2.main:app --port 8002 --reload`, `pytest`, and Postman/cURL execution.
8. **Verify**:
   - Run `pytest -v week_1/homework/activity_2/tests/test_inventory_api.py`.
   - Validate Postman JSON files with `json.load`.
   - Confirm every checklist item below passes:
     - [ ] List all products (`GET /products`)
     - [ ] Filter low-stock products (`low_stock=true` and `low_stock=false`, plus `category`)
     - [ ] Create a valid product (`201 Created`)
     - [ ] Reject duplicate `product_name` (`409 Conflict`, case-insensitive)
     - [ ] Reject a product with negative `quantity` (`422`)
     - [ ] Sell 3 units and verify reduced stock + `total_amount` (`200 OK`)
     - [ ] Reject a sale above available stock (`409 Conflict`) and verify CSV unchanged
     - [ ] Restock 10 units and verify incremented stock (`200 OK`)
     - [ ] `PUT` replaces all product details; `PATCH` changes only `unit_price`
     - [ ] Reject deletion when `quantity > 0` (`409 Conflict`)
     - [ ] Allow deletion when `quantity == 0` (`204 No Content`) and preserve CSV header
