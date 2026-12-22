# Menu Explorer (`week_3/homework/menu_explorer`)

A responsive **TypeScript + FastAPI + PostgreSQL** web application for searching recipes via TheMealDB API, viewing dish details in a native `<dialog>` modal, and saving/removing favorites in a PostgreSQL-backed **My Menu** panel.

---

![Menu Explorer](images/menu_explorer.png "menu explorer website")
![Menu Details](images/menu_details.png "menu details modal view")

---

## Project Structure

```text
week_3/homework/menu_explorer/
├── front_end/
│   ├── index.html                        # Semantic HTML + <dialog> detail modal
│   ├── styles.css                        # CSS variables, responsive CSS Grid, mobile media query
│   ├── src/
│   │   └── app.ts                        # Strict TypeScript (zero `any`), delegated events, lazy lookup
│   ├── data/
│   │   └── sample_search_response.json   # Offline test fixture
│   ├── package.json
│   ├── tsconfig.json                     # strict: true
│   └── test_frontend.ts                  # Frontend unit tests (toMeal, searchMeals, saveToMenu)
├── back_end/
│   ├── main.py                           # FastAPI app, lifespan init_db, CORS, exception handlers
│   ├── router.py                         # GET /menu, POST /menu, DELETE /menu/{meal_id}
│   ├── model.py                          # Pydantic SavedMeal model
│   ├── service.py                        # Pure MenuService + domain exceptions
│   ├── repository.py                     # Parameterized PostgreSQL CRUD (psycopg v3 + JSONB)
│   ├── connection.py                     # .env loader + get_connection() + init_db()
│   ├── schema.sql                        # saved_meals DDL
│   ├── .env.example
│   ├── requirements.txt
│   └── test_backend.py                   # Pytest service & FastAPI TestClient suite
├── .gitignore
├── ANSWERS.md
└── README.md
```

---

## 1. PostgreSQL Setup

Create the database in `psql` or pgAdmin:

```sql
CREATE DATABASE menu_explorer_db;
```

*(The `saved_meals` table is created automatically on FastAPI startup from `back_end/schema.sql`, or you can run `schema.sql` manually.)*

---

## 2. Backend Setup & Run (`back_end/`)

```powershell
cd week_3\homework\menu_explorer\back_end

# Create virtual environment and install dependencies
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Configure database URL
Copy-Item .env.example .env
# Edit .env and set your PostgreSQL password

# Start FastAPI server on port 8000
uvicorn main:app --port 8000 --reload
```

- **Swagger UI:** `http://127.0.0.1:8000/docs`

---

## 3. Frontend Setup, Build & Run (`front_end/`)

```powershell
cd week_3\homework\menu_explorer\front_end

# Install TypeScript & tsx
npm install

# Compile strict TypeScript -> dist/app.js
npm run build

# Serve index.html on port 5500 (matches CORS allow_origins)
python -m http.server 5500
```

Open `http://localhost:5500` in your browser.

---

## 4. Running Tests

### Backend Tests (`pytest`)
```powershell
cd week_3\homework\menu_explorer\back_end
pytest -v test_backend.py
```

### Frontend Tests (`tsx`)
```powershell
cd week_3\homework\menu_explorer\front_end
npm test
```
