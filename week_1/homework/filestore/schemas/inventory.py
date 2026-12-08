from pydantic import BaseModel, ConfigDict, Field


class InventoryItem(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_id: int = Field(gt=0)
    product_name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    unit_price: float = Field(ge=0)
    quantity: int = Field(ge=0)
    reorder_level: int = Field(ge=0)