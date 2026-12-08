from pathlib import Path
from pydantic import ValidationError

from schemas.inventory import InventoryItem
from storage.csv_repository import CSVRepository

CSV_PATH = Path("data/inventory.csv")

# Start from an empty file store (CSVRepository auto-creates CSV with header)
repo = CSVRepository(
    file_path=CSV_PATH,
    model=InventoryItem,
    id_field="product_id",
)

assert repo.get_all() == []

# 1. Create initial items from an empty store (IDs start at 1)
keyboard = repo.create({
    "product_name": "Keyboard",
    "category": "Accessories",
    "unit_price": 800,
    "quantity": 15,
    "reorder_level": 5,
})
mouse = repo.create({
    "product_name": "Mouse",
    "category": "Accessories",
    "unit_price": 450,
    "quantity": 4,
    "reorder_level": 5,
})
assert keyboard.product_id == 1
assert mouse.product_id == 2

# 2. Read & verify Python types
items = repo.get_all()
assert len(items) == 2
assert isinstance(items[0].product_id, int)
assert isinstance(items[0].unit_price, float)
assert items[0].product_name == "Keyboard"

# 3. Validation failure -> nothing saved, counter stays at 2
try:
    repo.create({
        "product_name": "Broken Item",
        "category": "Accessories",
        "unit_price": -50,  # Invalid
        "quantity": 5,
        "reorder_level": 2,
    })
except ValidationError as exc:
    print("Blocked invalid create:", exc.errors()[0]["msg"])

# 4. Update & Delete
updated = repo.update(mouse.product_id, {"quantity": 12})
assert updated.quantity == 12
repo.delete(mouse.product_id)

# Next ID after deleting 2 is 3 (never collides with deleted ID)
next_item = repo.create({
    "product_name": "Webcam",
    "category": "Accessories",
    "unit_price": 2500,
    "quantity": 6,
    "reorder_level": 2,
})
assert next_item.product_id == 3
print("Inventory CRUD verification passed.")
