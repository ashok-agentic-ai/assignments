import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import {
  mealsByCategory,
  saveToMenu,
  searchMeals,
  toMeal,
  type MealsResponse,
} from "./src/app.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const samplePath = join(__dirname, "data", "sample_search_response.json");

async function runTests(): Promise<void> {
  // 1. Test toMeal() on sample_search_response.json (3 real ingredients, 2 empty/whitespace + null)
  const rawSample = JSON.parse(readFileSync(samplePath, "utf-8")) as MealsResponse;
  assert.ok(rawSample.meals && rawSample.meals.length === 1);

  const firstRaw = rawSample.meals[0];
  assert.ok(firstRaw);
  const meal = toMeal(firstRaw);

  assert.equal(meal.id, "52795");
  assert.equal(meal.name, "Chicken Handi");
  assert.equal(meal.category, "Chicken");
  assert.equal(meal.area, "India");
  assert.equal(meal.hasFullDetails, true);
  assert.deepEqual(meal.ingredients, [
    "3 cloves Garlic",
    "1.2 kg Chicken",
    "2 finely chopped Onion",
  ]);
  console.log("[PASS] toMeal() extracts exactly 3 clean ingredients and skips empty/null slots");

  const originalFetch = globalThis.fetch;

  try {
    // 2. Test searchMeals() when API returns {"meals": null}
    globalThis.fetch = async () =>
      new Response(JSON.stringify({ meals: null }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });

    const emptyResult = await searchMeals("zzzz");
    assert.deepEqual(emptyResult, []);
    console.log("[PASS] searchMeals() returns [] when API responds with { meals: null }");

    // 3. Test mealsByCategory() lazy partial Meal mapping
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          meals: [
            {
              idMeal: "53016",
              strMeal: "Chick-Fil-A Sandwich",
              strMealThumb: "https://example.com/img.jpg",
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );

    const catMeals = await mealsByCategory("Chicken");
    assert.equal(catMeals.length, 1);
    assert.equal(catMeals[0]?.category, "Chicken");
    assert.equal(catMeals[0]?.hasFullDetails, false);
    console.log("[PASS] mealsByCategory() maps partial filter.php records with hasFullDetails=false");

    // 4. Test saveToMenu() outcomes: 201, 409, and network failure
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          meal_id: meal.id,
          name: meal.name,
          category: meal.category,
          area: meal.area,
          thumbnail: meal.thumbnail,
          ingredients: meal.ingredients,
        }),
        { status: 201, headers: { "Content-Type": "application/json" } }
      );
    const createdOutcome = await saveToMenu(meal);
    assert.equal(createdOutcome.kind, "created");

    globalThis.fetch = async () =>
      new Response(JSON.stringify({ detail: "Already exists" }), { status: 409 });
    const dupOutcome = await saveToMenu(meal);
    assert.equal(dupOutcome.kind, "duplicate");

    globalThis.fetch = async () => {
      throw new TypeError("fetch failed");
    };
    const netOutcome = await saveToMenu(meal);
    assert.equal(netOutcome.kind, "network_error");
    console.log("[PASS] saveToMenu() distinguishes 201, 409, and network failure");
  } finally {
    globalThis.fetch = originalFetch;
  }

  console.log("\nAll frontend tests passed!");
}

runTests().catch((err: unknown) => {
  console.error("Frontend test failed:", err);
  process.exitCode = 1;
});
