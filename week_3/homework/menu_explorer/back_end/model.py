from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SavedMeal(BaseModel):
    """Pydantic v2 schema for a meal saved to the customer's menu."""

    model_config = ConfigDict(str_strip_whitespace=True)

    meal_id: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=200)
    category: str = Field(default="", max_length=100)
    area: str = Field(default="", max_length=100)
    thumbnail: str = Field(default="")
    ingredients: list[str] = Field(default_factory=list)
