// Menu Explorer — Strict TypeScript Frontend (Zero `any`)

export const MEALDB_BASE_URL = "https://www.themealdb.com/api/json/v1/1";
export const MENU_API_BASE_URL = "http://127.0.0.1:8000";

export interface ApiMeal {
  idMeal: string;
  strMeal: string;
  strCategory: string | null;
  strArea: string | null;
  strInstructions: string | null;
  strMealThumb: string | null;
  [key: string]: string | null | undefined;
}

export interface ApiFilterMeal {
  idMeal: string;
  strMeal: string;
  strMealThumb: string | null;
}

export interface ApiCategoryItem {
  strCategory: string;
}

export interface MealsResponse {
  meals: ApiMeal[] | null;
}

export interface FilterMealsResponse {
  meals: ApiFilterMeal[] | null;
}

export interface CategoriesListResponse {
  meals: ApiCategoryItem[] | null;
}

export interface Meal {
  id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  instructions: string;
  ingredients: string[];
  hasFullDetails: boolean;
}

export interface SavedMealPayload {
  meal_id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  ingredients: string[];
}

export type SaveOutcome =
  | { kind: "created"; meal: SavedMealPayload }
  | { kind: "duplicate"; message: string }
  | { kind: "network_error"; message: string }
  | { kind: "error"; message: string };

/**
 * Part 2: Convert a raw TheMealDB ApiMeal into a clean Meal object.
 * Loops through ingredient/measure slots 1..20, skipping empty/whitespace/null entries.
 */
export function toMeal(raw: ApiMeal): Meal {
  const ingredients: string[] = [];

  for (let i = 1; i <= 20; i += 1) {
    const rawIngredient = raw[`strIngredient${i}`];
    const ingredient = typeof rawIngredient === "string" ? rawIngredient.trim() : "";
    if (!ingredient) {
      continue;
    }

    const rawMeasure = raw[`strMeasure${i}`];
    const measure = typeof rawMeasure === "string" ? rawMeasure.trim() : "";
    ingredients.push(measure ? `${measure} ${ingredient}` : ingredient);
  }

  return {
    id: raw.idMeal.trim(),
    name: raw.strMeal.trim(),
    category: (raw.strCategory ?? "").trim(),
    area: (raw.strArea ?? "").trim(),
    thumbnail: (raw.strMealThumb ?? "").trim(),
    instructions: (raw.strInstructions ?? "").trim(),
    ingredients,
    hasFullDetails: true,
  };
}

/**
 * Part 3.1: Search meals by name via search.php?s=<term>.
 * Returns [] when the API responds with {"meals": null}.
 */
export async function searchMeals(term: string): Promise<Meal[]> {
  const url = `${MEALDB_BASE_URL}/search.php?s=${encodeURIComponent(term.trim())}`;
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Meal search failed (HTTP ${response.status}).`);
  }

  const data = (await response.json()) as MealsResponse;
  if (!data.meals) {
    return [];
  }

  return data.meals.map(toMeal);
}

/**
 * Part 3.2: Fetch category names from list.php?c=list.
 */
export async function fetchCategories(): Promise<string[]> {
  const url = `${MEALDB_BASE_URL}/list.php?c=list`;
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to load categories (HTTP ${response.status}).`);
  }

  const data = (await response.json()) as CategoriesListResponse;
  if (!data.meals) {
    return [];
  }

  return data.meals
    .map((item) => item.strCategory.trim())
    .filter((name) => name.length > 0)
    .sort((a, b) => a.localeCompare(b));
}

/**
 * Part 3.3: Fetch meals by category via filter.php?c=<category>.
 * Strategy: Lazy lookup on demand — populate cards immediately with known fields
 * (id, name, category, thumbnail) and fetch full details via lookup.php?i=<id>
 * only when the user clicks Details or Save.
 */
export async function mealsByCategory(category: string): Promise<Meal[]> {
  const url = `${MEALDB_BASE_URL}/filter.php?c=${encodeURIComponent(category.trim())}`;
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Category filter failed (HTTP ${response.status}).`);
  }

  const data = (await response.json()) as FilterMealsResponse;
  if (!data.meals) {
    return [];
  }

  return data.meals.map((item) => ({
    id: item.idMeal.trim(),
    name: item.strMeal.trim(),
    category: category.trim(),
    area: "",
    thumbnail: (item.strMealThumb ?? "").trim(),
    instructions: "",
    ingredients: [],
    hasFullDetails: false,
  }));
}

/**
 * Lazy detail lookup for a single meal returned by filter.php.
 */
export async function lookupMealById(mealId: string): Promise<Meal | null> {
  const url = `${MEALDB_BASE_URL}/lookup.php?i=${encodeURIComponent(mealId)}`;
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Meal detail lookup failed (HTTP ${response.status}).`);
  }

  const data = (await response.json()) as MealsResponse;
  const first = data.meals?.[0];
  return first ? toMeal(first) : null;
}

/**
 * Part 5.3 & 5.4: Save a meal to the FastAPI backend via POST /menu.
 */
export async function saveToMenu(meal: Meal): Promise<SaveOutcome> {
  const payload: SavedMealPayload = {
    meal_id: meal.id,
    name: meal.name,
    category: meal.category,
    area: meal.area,
    thumbnail: meal.thumbnail,
    ingredients: meal.ingredients,
  };

  try {
    const response = await fetch(`${MENU_API_BASE_URL}/menu`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (response.status === 201) {
      const saved = (await response.json()) as SavedMealPayload;
      return { kind: "created", meal: saved };
    }

    if (response.status === 409) {
      return {
        kind: "duplicate",
        message: `"${meal.name}" is already saved on your menu.`,
      };
    }

    return {
      kind: "error",
      message: `Could not save "${meal.name}" (server returned HTTP ${response.status}).`,
    };
  } catch {
    return {
      kind: "network_error",
      message: "Menu server is not reachable. Please make sure the FastAPI backend is running.",
    };
  }
}

export async function fetchSavedMenu(): Promise<SavedMealPayload[]> {
  const response = await fetch(`${MENU_API_BASE_URL}/menu`);
  if (!response.ok) {
    throw new Error(`Menu server returned HTTP ${response.status}.`);
  }
  return (await response.json()) as SavedMealPayload[];
}

export async function deleteFromMenu(mealId: string): Promise<boolean> {
  const response = await fetch(
    `${MENU_API_BASE_URL}/menu/${encodeURIComponent(mealId)}`,
    { method: "DELETE" }
  );
  if (response.status === 404) {
    return false;
  }
  if (!response.ok) {
    throw new Error(`Failed to remove meal (HTTP ${response.status}).`);
  }
  return true;
}

// ---------------------------------------------------------------------------
// Browser UI Controller (only runs when DOM is present)
// ---------------------------------------------------------------------------

const currentMealsById = new Map<string, Meal>();
let savedMenuItems: SavedMealPayload[] = [];

function setStatus(
  message: string,
  tone: "normal" | "error" | "success" = "normal"
): void {
  const statusEl = document.getElementById("status");
  if (!statusEl) {
    return;
  }
  statusEl.textContent = message;
  statusEl.className =
    tone === "error"
      ? "status-line status-error"
      : tone === "success"
      ? "status-line status-success"
      : "status-line";
}

function setMenuStatus(
  message: string,
  tone: "normal" | "error" | "success" = "normal"
): void {
  const menuStatusEl = document.getElementById("menu-status");
  if (!menuStatusEl) {
    return;
  }
  menuStatusEl.textContent = message;
  menuStatusEl.className =
    tone === "error"
      ? "status-line status-error"
      : tone === "success"
      ? "status-line status-success"
      : "status-line";
}

function renderMeals(meals: Meal[]): void {
  const resultsEl = document.getElementById("results");
  if (!resultsEl) {
    return;
  }

  resultsEl.innerHTML = "";
  currentMealsById.clear();

  if (meals.length === 0) {
    setStatus("No meals found.");
    return;
  }

  const fragment = document.createDocumentFragment();
  for (const meal of meals) {
    currentMealsById.set(meal.id, meal);

    const card = document.createElement("article");
    card.className = "meal-card";

    const img = document.createElement("img");
    img.src = meal.thumbnail;
    img.alt = meal.name;
    img.loading = "lazy";
    card.appendChild(img);

    const body = document.createElement("div");
    body.className = "meal-card-body";

    const title = document.createElement("h3");
    title.className = "meal-card-title";
    title.textContent = meal.name;
    body.appendChild(title);

    const meta = document.createElement("p");
    meta.className = "meal-card-meta";
    const metaParts = [meal.category, meal.area].filter((part) => part.length > 0);
    meta.textContent = metaParts.join(" • ") || "Click Details for more info";
    body.appendChild(meta);

    const actions = document.createElement("div");
    actions.className = "meal-card-actions";

    const detailsBtn = document.createElement("button");
    detailsBtn.type = "button";
    detailsBtn.className = "btn btn-secondary";
    detailsBtn.textContent = "Details";
    detailsBtn.dataset.action = "details";
    detailsBtn.dataset.mealId = meal.id;

    const saveBtn = document.createElement("button");
    saveBtn.type = "button";
    saveBtn.className = "btn btn-primary";
    saveBtn.textContent = "Save";
    saveBtn.dataset.action = "save";
    saveBtn.dataset.mealId = meal.id;

    actions.appendChild(detailsBtn);
    actions.appendChild(saveBtn);
    body.appendChild(actions);

    card.appendChild(body);
    fragment.appendChild(card);
  }

  resultsEl.appendChild(fragment);
  setStatus(`Found ${meals.length} meal(s).`);
}

function renderSavedMenu(items: SavedMealPayload[]): void {
  const listEl = document.getElementById("saved-menu-list");
  if (!listEl) {
    return;
  }

  listEl.innerHTML = "";

  if (items.length === 0) {
    setMenuStatus("No dishes saved yet.");
    return;
  }

  setMenuStatus(`${items.length} dish(es) saved.`);

  const fragment = document.createDocumentFragment();
  for (const item of items) {
    const li = document.createElement("li");
    li.className = "saved-menu-item";

    const img = document.createElement("img");
    img.src = item.thumbnail;
    img.alt = item.name;
    li.appendChild(img);

    const info = document.createElement("div");
    info.className = "saved-menu-info";

    const nameSpan = document.createElement("span");
    nameSpan.className = "saved-menu-name";
    nameSpan.textContent = item.name;
    info.appendChild(nameSpan);

    const metaSpan = document.createElement("span");
    metaSpan.className = "saved-menu-meta";
    metaSpan.textContent = [item.category, item.area].filter(Boolean).join(" • ");
    info.appendChild(metaSpan);

    li.appendChild(info);

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn-danger";
    removeBtn.textContent = "Remove";
    removeBtn.dataset.removeId = item.meal_id;
    li.appendChild(removeBtn);

    fragment.appendChild(li);
  }

  listEl.appendChild(fragment);
}

async function ensureFullMealDetails(meal: Meal): Promise<Meal> {
  if (meal.hasFullDetails) {
    return meal;
  }
  const fullMeal = await lookupMealById(meal.id);
  if (!fullMeal) {
    return meal;
  }
  currentMealsById.set(fullMeal.id, fullMeal);
  return fullMeal;
}

function openMealDetailModal(meal: Meal): void {
  const dialog = document.getElementById("meal-detail-dialog") as HTMLDialogElement | null;
  const titleEl = document.getElementById("detail-title");
  const imgEl = document.getElementById("detail-image") as HTMLImageElement | null;
  const metaEl = document.getElementById("detail-meta");
  const ingredientsEl = document.getElementById("detail-ingredients");
  const instructionsEl = document.getElementById("detail-instructions");

  if (!dialog || !titleEl || !imgEl || !metaEl || !ingredientsEl || !instructionsEl) {
    return;
  }

  titleEl.textContent = meal.name;
  imgEl.src = meal.thumbnail;
  imgEl.alt = meal.name;
  metaEl.textContent = [meal.category, meal.area].filter(Boolean).join(" • ");

  ingredientsEl.innerHTML = "";
  for (const ingredient of meal.ingredients) {
    const li = document.createElement("li");
    li.textContent = ingredient;
    ingredientsEl.appendChild(li);
  }

  instructionsEl.textContent = meal.instructions || "No instructions provided.";
  dialog.showModal();
}

async function loadCategories(): Promise<void> {
  const selectEl = document.getElementById("category-select") as HTMLSelectElement | null;
  if (!selectEl) {
    return;
  }

  try {
    const categories = await fetchCategories();
    for (const category of categories) {
      const option = document.createElement("option");
      option.value = category;
      option.textContent = category;
      selectEl.appendChild(option);
    }
  } catch {
    setStatus("Could not load meal categories. You can still search by name.", "error");
  }
}

async function loadSavedMenu(): Promise<void> {
  setMenuStatus("Loading saved menu...");
  try {
    savedMenuItems = await fetchSavedMenu();
    renderSavedMenu(savedMenuItems);
  } catch {
    setMenuStatus(
      "Menu server is not reachable. Start the FastAPI backend on port 8000.",
      "error"
    );
  }
}

function initApp(): void {
  const searchForm = document.getElementById("search-form") as HTMLFormElement | null;
  const searchInput = document.getElementById("search-input") as HTMLInputElement | null;
  const categorySelect = document.getElementById("category-select") as HTMLSelectElement | null;
  const resultsEl = document.getElementById("results");
  const savedListEl = document.getElementById("saved-menu-list");
  const dialog = document.getElementById("meal-detail-dialog") as HTMLDialogElement | null;
  const closeDialogBtn = document.getElementById("close-dialog-btn");

  if (searchForm && searchInput) {
    searchForm.addEventListener("submit", async (event: SubmitEvent) => {
      event.preventDefault();
      const term = searchInput.value.trim();
      if (!term) {
        return;
      }

      if (categorySelect) {
        categorySelect.value = "";
      }

      setStatus(`Loading results for "${term}"...`);
      try {
        const meals = await searchMeals(term);
        renderMeals(meals);
      } catch {
        setStatus(
          "Unable to reach the recipe service. Please check your connection and try again.",
          "error"
        );
      }
    });
  }

  if (categorySelect) {
    categorySelect.addEventListener("change", async () => {
      const category = categorySelect.value.trim();
      if (!category) {
        return;
      }

      setStatus(`Loading ${category} dishes...`);
      try {
        const meals = await mealsByCategory(category);
        renderMeals(meals);
      } catch {
        setStatus(
          "Unable to load dishes for that category. Please check your connection and try again.",
          "error"
        );
      }
    });
  }

  // Part 5.2: Single delegated click listener on #results for all Save & Details buttons
  if (resultsEl) {
    resultsEl.addEventListener("click", async (event: MouseEvent) => {
      const target = event.target;
      if (!(target instanceof HTMLElement)) {
        return;
      }

      const button = target.closest<HTMLButtonElement>("button[data-action][data-meal-id]");
      if (!button) {
        return;
      }

      const action = button.dataset.action;
      const mealId = button.dataset.mealId;
      if (!mealId) {
        return;
      }

      const meal = currentMealsById.get(mealId);
      if (!meal) {
        return;
      }

      if (action === "details") {
        setStatus(`Loading details for "${meal.name}"...`);
        try {
          const fullMeal = await ensureFullMealDetails(meal);
          setStatus(`Showing details for "${fullMeal.name}".`);
          openMealDetailModal(fullMeal);
        } catch {
          setStatus("Could not load meal details. Please try again.", "error");
        }
      } else if (action === "save") {
        setMenuStatus(`Saving "${meal.name}"...`);
        try {
          const fullMeal = await ensureFullMealDetails(meal);
          const outcome = await saveToMenu(fullMeal);

          if (outcome.kind === "created") {
            savedMenuItems = [outcome.meal, ...savedMenuItems];
            renderSavedMenu(savedMenuItems);
            setMenuStatus(`Saved "${outcome.meal.name}" to your menu.`, "success");
          } else if (outcome.kind === "duplicate") {
            setMenuStatus(outcome.message, "normal");
          } else {
            setMenuStatus(outcome.message, "error");
          }
        } catch {
          setMenuStatus(
            "Could not load full dish details before saving. Please try again.",
            "error"
          );
        }
      }
    });
  }

  // Delegated click listener for Remove buttons in "My menu"
  if (savedListEl) {
    savedListEl.addEventListener("click", async (event: MouseEvent) => {
      const target = event.target;
      if (!(target instanceof HTMLElement)) {
        return;
      }

      const removeBtn = target.closest<HTMLButtonElement>("button[data-remove-id]");
      const mealId = removeBtn?.dataset.removeId;
      if (!mealId) {
        return;
      }

      try {
        const removed = await deleteFromMenu(mealId);
        if (removed) {
          savedMenuItems = savedMenuItems.filter((item) => item.meal_id !== mealId);
          renderSavedMenu(savedMenuItems);
          setMenuStatus("Dish removed from your menu.", "success");
        } else {
          setMenuStatus("Dish was already removed.", "normal");
        }
      } catch {
        setMenuStatus(
          "Menu server is not reachable. Could not remove dish.",
          "error"
        );
      }
    });
  }

  if (closeDialogBtn && dialog) {
    closeDialogBtn.addEventListener("click", () => dialog.close());
  }

  void loadCategories();
  void loadSavedMenu();
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", initApp);
}
