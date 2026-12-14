##### Proposed Folder structure
```text

  expense_api/
    data/expenses.csv
    data/expenses.json      (created by load_csv.py)
    data/schema.sql
    load_csv.py             Part A
    models.py               Part B
    service.py              Part C
    database.py             Part D
    seed_db.py              Part D
    repository.py           Part D
    main.py                 Part E
    .env.example            never submit your real .env
    .gitignore              must list .env
    requirements.txt
    ANSWERS.md              Part G

```

## Project Structure

```text
week_2/homework/expense_api/
├── main.py                      # FastAPI app, startup lifespan, global exception handlers
├── model/
│   └── expense.py               # Pydantic v2 model schema
├── db/
│   ├── database.py              # Connection to Postgresql DB
│   └── repository.py            # Postgresql CRUD methods
├── services/
│   ├── expense_service.py       # Business rules 
│   └── exceptions.py            # BusinessRuleError
├── api/
│   └── expense_router.py        # HTTP endpoints (thin layer)
├── etl/                         # Ingestion pipeline
│   ├── load_csv.py              # Transforms CSV to JSON
|   └── seed_db.py               # Populate Postgressql db
├── data/                        # CSV and JSON files 
│   ├── expenses.csv
│   ├── expenses.json            # Created by load_csv.py
│   └── expense_schema.sql
├── tests/
│   └── test_expense_api.py      # FastAPI TestClient suite
│   └── test_expense_service.py  # Pytest for Service layer
└── postman/
│   ├── course_expense_api.postman_collection.json
│   ├── course_expense_api.postman_environment.json
│   └── course_expense_api_curls.txt
├── requirements.txt             # pip
├── ANSWERS.md
├── dependencies.py              # Repository & ExpenseService wiring
├── .gitignore                   # list .env
├── .env

```

---

## Implementation Steps

### Python Environment 

1. Create a virtual environment and install:
     pip install fastapi uvicorn pydantic "psycopg[binary]" python-dotenv

### Postgres DB 

1. CREATE DATABASE expensedb;
    1. expensedb
    2. CREATE TABLE using data/schema.sql
    3. import test data from seed.sql - optional

### Model

1. Create schema using pydantic in expense.py 

    ``` text
    id        int, required
    employee  optional text, default None
    category  text, required
    amount    number, must be greater than 0
    status    text, default "PENDING"
    ```
2. allowed status values : INVALID, FINANCE_REVIEW, MANAGER_REVIEW, AUTO_APPROVE.

### DB Connection Layer 

1. Create .env
    1. DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/expensedb
2. database.py: 
    1. load .env with load_dotenv, 
    2. read DATABASE_URL, and
    3. give get_connection() which returns
        1. psycopg.connect(DATABASE_URL, row_factory=dict_row)
3. repository.py: four functions. This is the ONLY file that talks
   to PostgreSQL.
     - get_all_expenses()        list of dicts, ordered by id
     - get_expense(expense_id)   one dict, or None
     - add_expense(expense)      INSERT ... RETURNING *, returns the dict
     - delete_expense(expense_id)  True if a row was deleted, else False

Remember: amount comes back from PostgreSQL as a Decimal. FastAPI
turns it into a normal JSON number, and the chef can compare it with
normal numbers.

### Service layer

1. Write service.py. 
    1. use database.py for access to postgres.

    2. methods to implement:
        - determine_approval(expense)
            - takes one expense dict, returns one of INVALID, FINANCE_REVIEW, MANAGER_REVIEW, AUTO_APPROVE.
            - Follow the below business rules:

            ``` text
                Check in this order. The first rule that matches wins.

                1. No employee name                      INVALID
                2. amount greater than 50000             FINANCE_REVIEW
                3. amount 10000 or more                  MANAGER_REVIEW
                4. category EQUIPMENT and amount 5000
                    or more                               MANAGER_REVIEW
                5. anything else                         AUTO_APPROVE

                Watch the boundaries:
                - exactly 50000 is MANAGER_REVIEW (not FINANCE_REVIEW)
                - exactly 10000 is MANAGER_REVIEW
                - EQUIPMENT 5000 is MANAGER_REVIEW but EQUIPMENT 4999.99 is AUTO_APPROVE
            ```

        - with_approval(expense)
            returns a copy of the dict with an "approval" key added.

        - summarize(expenses)
            takes a list of expense dicts and returns:
            ``` JSON
                {
                    "total_claims": <int>,
                    "total_amount": <float, rounded to 2 decimals>,
                    "by_approval" : {"AUTO_APPROVE": n, "MANAGER_REVIEW": n,
                                    "FINANCE_REVIEW": n, "INVALID": n},
                    "by_category" : {"TRAVEL": amount, "MEALS": amount, ...}
                }
            ```
            (by_category holds the sum of amounts for each category.)

Test the chef on the 13 loaded records before moving on. The expected
answers are in the table at the end of Part G.

### API Endpoint

Write main.py. It must have no open(), no import json and no SQL.
It only takes requests, asks the storekeeper and the chef, and replies.

    | Action | URL path       | Description    |
    | ------ | -----------    | -------------- |
    | GET    | /expenses      | every expense with its "approval" added |
    | GET    | /expenses/{id} |  1. one expense with "approval" 
    |        |                |  2. 404 if it does not exist |
    | POST   |  /expenses     |   body is an Expense (with its own id) saves it, returns it with "approval" |
    |        |                | 400 if the id already exists |
    |        |                | 422 automatically for a bad body |
    | DELETE | /expenses/{id} | 200 {"deleted": id}, or 404 if missing |
    | GET    | /summary       | the result of service.summarize(...) |

Run it:  
> uvicorn main:app --reload     


### ETL Ingestion Pipeline 

1. Write load_csv.py. It reads data/expenses.csv and writes
data/expenses.json.
    - Use csv.DictReader.
    - Convert id to int and amount to float inside a try/except
    ValueError. A row that cannot be converted is skipped.
    - Skip a row if amount is zero or negative.
    - Skip a row if its id was already loaded (keep the FIRST one).
    - An empty employee becomes None (JSON null). Do NOT skip it.
    The chef will mark it INVALID later.
    - Every loaded row gets "status": "PENDING".
    - Write the list with json.dump (indent=2).
    - Print a summary line.

2. Each record in expenses.json looks like this:
    ``` JSON
        {   
            "id": 1, 
            "employee": "Asha Raman", 
            "category": "TRAVEL",
            "amount": 4200.0, 
            "status": "PENDING"
        }
    ```

3. EXPECTED PRINTED RESULT
  Loaded 13, skipped 3 (ids 9, 10, 5)

4. Check yourself: expenses.json holds 13 records, id 7 has
"employee": null, and ids 9 and 10 are not in the file.

5. seed_db.py: read data/expenses.json and INSERT each record into the
   expenses table. Use %s placeholders. Never build SQL with an
   f-string. Running it twice should not create duplicates (clear
   the table first, or skip rows that already exist).
6. Check in psql:  SELECT COUNT(*) FROM expenses;   -> 13

### Testing

1. Use Swagger (/docs) for every check. Tick each one.

2. EXPECTED APPROVALS FROM GET /expenses  (13 rows)

    ``` text  
        id  employee      category    amount      approval
        --  ------------  ----------  ----------  --------------
        1  Asha Raman    TRAVEL         4200.00  AUTO_APPROVE
        2  Brian Cole    MEALS           850.50  AUTO_APPROVE
        3  Chitra Devi   EQUIPMENT      5000.00  MANAGER_REVIEW
        4  Dev Patel     TRAINING      10000.00  MANAGER_REVIEW
        5  Elena Ruiz    TRAVEL        52000.00  FINANCE_REVIEW
        6  Farid Khan    EQUIPMENT      4999.99  AUTO_APPROVE
        7  (none)        MEALS          1200.00  INVALID
        8  Gita Menon    TRAINING      50000.00  MANAGER_REVIEW
        11  Jon Park      EQUIPMENT     75000.00  FINANCE_REVIEW
        12  Kavya Nair    MEALS           300.00  AUTO_APPROVE
        13  Liam Chen     TRAINING       9999.99  AUTO_APPROVE
        14  Maya Iyer     TRAVEL        15000.00  MANAGER_REVIEW
        15  Noah Fox      EQUIPMENT     12000.00  MANAGER_REVIEW
    ```
3. EXPECTED GET /summary (before any POST or DELETE)
    ``` json
        {
            "total_claims": 13,
            "total_amount": 240550.48,
            "by_approval": {
                            "AUTO_APPROVE": 5, 
                            "MANAGER_REVIEW": 5,
                            "FINANCE_REVIEW": 2, 
                            "INVALID": 1
                        },
            "by_category": {
                            "TRAVEL": 71200.0, 
                            "MEALS": 2350.5,
                            "EQUIPMENT": 96999.99, 
                            "TRAINING": 69999.99
                        }
        }
    ```

4. TEST CHECKLIST
    - [ ] load_csv.py prints: Loaded 13, skipped 3 (ids 9, 10, 5)
    - [ ] SELECT COUNT(*) FROM expenses;  gives 13
    - [ ] GET /expenses gives 13 rows and the approvals match the table
    - [ ] GET /expenses/8 gives MANAGER_REVIEW (exactly 50000)
    - [ ] GET /expenses/7 gives INVALID
    - [ ] GET /expenses/999 gives 404
    - [ ] POST {"id": 20, "employee": "Test User", "category": "TRAVEL",
                "amount": 60000} returns FINANCE_REVIEW
    - [ ] POST the same body again gives 400
    - [ ] POST {"id": 21, "employee": "Bad", "category": "MEALS",
                "amount": "abc"} gives 422 with a clear message
    - [ ] POST {"id": 22, "employee": "Neg", "category": "MEALS",
                "amount": -5} gives 422 ("greater than 0")
    - [ ] GET /summary now shows total_claims 14
    - [ ] DELETE /expenses/20 gives 200, a second DELETE gives 404
    - [ ] Stop and restart uvicorn: your data is still in PostgreSQL
    - [ ] In psql, try to INSERT an expense with amount -1. The database
        refuses it (CHECK constraint)
    - [ ] main.py has no open(), no json import, no SQL
    - [ ] repository.py has no business rules
    - [ ] .env is NOT in your submission
