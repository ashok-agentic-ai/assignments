from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from ..dependencies import get_inventory_service
from ..schemas.product_dto import (
    ProductCreate,
    ProductPatch,
    ProductReplace,
    ProductResponse,
    RestockResponse,
    SellResponse,
    StockAdjustmentRequest,
)
from ..services.inventory_service import InventoryService

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=list[ProductResponse], status_code=status.HTTP_200_OK)
def list_products(
    category: str | None = Query(
        default=None, description="Exact category match (case-insensitive)"
    ),
    low_stock: bool | None = Query(
        default=None,
        description="true = quantity <= reorder_level; false = quantity > reorder_level",
    ),
    service: InventoryService = Depends(get_inventory_service),
) -> list[ProductResponse]:
    """Return all products matching optional category and low_stock filters."""
    records = service.list_products(category=category, low_stock=low_stock)
    return [ProductResponse.model_validate(record) for record in records]


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
)
def get_product(
    product_id: int,
    service: InventoryService = Depends(get_inventory_service),
) -> ProductResponse:
    """Return a single product by ID, or 404 if missing."""
    record = service.get_product(product_id)
    return ProductResponse.model_validate(record)


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    payload: ProductCreate,
    service: InventoryService = Depends(get_inventory_service),
) -> ProductResponse:
    """Add a new product with a server-generated product_id."""
    record = service.create_product(payload)
    return ProductResponse.model_validate(record)


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
)
def replace_product(
    product_id: int,
    payload: ProductReplace,
    service: InventoryService = Depends(get_inventory_service),
) -> ProductResponse:
    """Replace all editable fields of an existing product, preserving product_id."""
    record = service.replace_product(product_id, payload)
    return ProductResponse.model_validate(record)


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
)
def patch_product(
    product_id: int,
    payload: ProductPatch,
    service: InventoryService = Depends(get_inventory_service),
) -> ProductResponse:
    """Partially update only the supplied fields of an existing product."""
    record = service.patch_product(product_id, payload)
    return ProductResponse.model_validate(record)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_product(
    product_id: int,
    service: InventoryService = Depends(get_inventory_service),
) -> Response:
    """Delete a product only when quantity == 0; return 409 if stock remains."""
    service.delete_product(product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{product_id}/sell",
    response_model=SellResponse,
    status_code=status.HTTP_200_OK,
)
def sell_product(
    product_id: int,
    payload: StockAdjustmentRequest,
    service: InventoryService = Depends(get_inventory_service),
) -> SellResponse:
    """Subtract sold quantity from stock if sufficient stock exists; else 409."""
    return service.sell_product(product_id, payload.quantity)


@router.post(
    "/{product_id}/restock",
    response_model=RestockResponse,
    status_code=status.HTTP_200_OK,
)
def restock_product(
    product_id: int,
    payload: StockAdjustmentRequest,
    service: InventoryService = Depends(get_inventory_service),
) -> RestockResponse:
    """Increment current stock by the supplied positive integer quantity."""
    return service.restock_product(product_id, payload.quantity)
