CREATE TABLE IF NOT EXISTS saved_meals (
    meal_id     VARCHAR(32) PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    category    VARCHAR(100) NOT NULL DEFAULT '',
    area        VARCHAR(100) NOT NULL DEFAULT '',
    thumbnail   TEXT NOT NULL DEFAULT '',
    ingredients JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
