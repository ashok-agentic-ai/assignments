# Menu Explorer — Architecture & Reflection Answers

## 1. Why does `{"meals": null}` need special handling, and what happens if you forget it?

When no recipes match a search term, TheMealDB returns `{"meals": null}` instead of `{"meals": []}`. Because `null` is not an array, calling `data.meals.map(toMeal)` without checking `if (!data.meals) return [];` throws a runtime `TypeError: Cannot read properties of null (reading 'map')` and breaks the empty-state UI. Typing `meals: ApiMeal[] | null` in `MealsResponse` forces TypeScript strict mode to catch that missing check at compile time.

## 2. What is the difference between `interface ApiMeal` and `interface Meal`, and why keep both?

`ApiMeal` mirrors the messy external wire format returned by TheMealDB (`strMeal`, nullable `strArea`, and 40 flat `strIngredient1..20` / `strMeasure1..20` fields). `Meal` is our clean internal domain model with a single normalized `ingredients: string[]` array and guaranteed non-null strings. Keeping them separate isolates external API quirks inside `toMeal()` so the UI rendering, modal, and backend POST code never have to deal with raw `strIngredientN` slots.

## 3. Why did the browser need CORS headers from your FastAPI, and where in `main.py` are they set?

Browsers enforce the Same-Origin Policy, blocking JavaScript on `http://localhost:5500` from reading responses or sending JSON `POST`/`DELETE` requests to a different origin (`http://127.0.0.1:8000`) unless the server explicitly permits it. In `back_end/main.py`, `app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["GET", "POST", "DELETE", "OPTIONS"], allow_headers=["Content-Type"])` adds the required `Access-Control-Allow-*` headers so both preflight `OPTIONS` requests and API calls succeed.

## 4. What is event delegation, and what did it save you from writing?

Event delegation attaches a single `click` listener to a stable parent container (`#results`) instead of attaching individual listeners to every Save and Details button inside dynamically created cards. Inside the handler, `target.closest("button[data-action][data-meal-id]")` identifies which button and meal ID were clicked. This avoids re-binding and cleaning up dozens of listeners every time search results are cleared and re-rendered.

## 5. Your decision for `filter.php` results (Part 3), and one trade-off of it.

I chose **lazy lookup on demand**: `mealsByCategory()` immediately renders cards using the partial `filter.php` data (`id`, `name`, `category`, `thumbnail`) with `hasFullDetails: false`, and only calls `lookup.php?i=<id>` when the user clicks **Details** or **Save** (caching the result in `currentMealsById`). The main trade-off is a brief extra network request on the first Details/Save click for a category-filtered meal, in exchange for fast initial rendering and avoiding dozens of simultaneous requests against TheMealDB's shared test key.

## 6. One bug you hit, how you found it, and how you fixed it.

With `noUncheckedIndexedAccess: true` enabled in strict TypeScript, indexing `raw[\`strIngredient${i}\`]` and `data.meals?.[0]` produced compiler errors because indexed lookups can return `undefined`. The TypeScript compiler (`tsc --noEmit`) flagged these immediately before runtime, and I fixed them by narrowing with `typeof rawIngredient === "string"` and checking `const first = data.meals?.[0]; return first ? toMeal(first) : null;`.
