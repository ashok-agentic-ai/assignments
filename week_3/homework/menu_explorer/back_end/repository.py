from __future__ import annotations

from typing import Any

from connection import get_connection


def get_all_meals() -> list[dict[str, Any]]:
    """Return all saved meals ordered by newest first."""
    sql = """
        SELECT meal_id, name, category, area, thumbnail, ingredients
        FROM saved_meals
        ORDER BY created_at DESC, meal_id ASC
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]


def get_meal(meal_id: str) -> dict[str, Any] | None:
    """Return a single saved meal by meal_id, or None if not found."""
    sql = """
        SELECT meal_id, name, category, area, thumbnail, ingredients
        FROM saved_meals
        WHERE meal_id = %s
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (meal_id,))
            row = cursor.fetchone()
    return dict(row) if row is not None else None


def add_meal(meal: dict[str, Any]) -> dict[str, Any]:
    """Insert a new saved meal into PostgreSQL and return the saved row."""
    from psycopg.types.json import Jsonb

    sql = """
        INSERT INTO saved_meals (meal_id, name, category, area, thumbnail, ingredients)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING meal_id, name, category, area, thumbnail, ingredients
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                sql,
                (
                    meal["meal_id"],
                    meal["name"],
                    meal.get("category", ""),
                    meal.get("area", ""),
                    meal.get("thumbnail", ""),
                    Jsonb(meal.get("ingredients", [])),
                ),
            )
            row = cursor.fetchone()
        conn.commit()
    return dict(row)


def delete_meal(meal_id: str) -> bool:
    """Delete a saved meal by meal_id; return True if a row was removed."""
    sql = "DELETE FROM saved_meals WHERE meal_id = %s"
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, (meal_id,))
            deleted = cursor.rowcount > 0
        conn.commit()
    return deleted


class PostgresMenuRepository:
    """Repository facade delegating CRUD calls to PostgreSQL functions."""

    def get_all_meals(self) -> list[dict[str, Any]]:
        return get_all_meals()

    def get_meal(self, meal_id: str) -> dict[str, Any] | None:
        return get_meal(meal_id)

    def add_meal(self, meal: dict[str, Any]) -> dict[str, Any]:
        return add_meal(meal)

    def delete_meal(self, meal_id: str) -> bool:
        return delete_meal(meal_id)
