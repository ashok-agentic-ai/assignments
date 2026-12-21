# Invoice Management Portal (`week_3/day_6/classroom/index.html`)

A self-contained browser UI built with **HTML, CSS, and pure native JavaScript** (zero external libraries) that implements full **CRUD** operations against the FastAPI Invoice Approval API (`http://127.0.0.1:8000/invoices`).

---

## How to Run

1. **Start the FastAPI backend** (from `week_2/day_3/invoice_api/`):
   ```powershell
   cd week_2\day_3\invoice_api
   uvicorn main:app --port 8000 --reload
   ```
   *(Ensure `CORSMiddleware` is enabled in `main.py` — already configured.)*
2. **Open the UI:** Open `week_3/day_6/classroom/index.html` directly in any modern browser.

---

## Design Choices

| Decision Area | Choice Made | Why |
| :--- | :--- | :--- |
| **Zero External Libraries** | Pure browser-native APIs (`fetch`, `document.createElement`, `addEventListener`, `window.confirm`) in a single `index.html` | Runs directly from disk (`file://`) with no bundler, build step, or CDN dependencies. |
| **Dual-Mode Form (Create vs. Edit)** | Reuse Section 1 form for both modes; clicking an Invoice ID switches to **Edit mode** (`Save`, `Delete`, `Cancel`), and completing Save/Delete/Cancel returns to **Create mode** | Keeps the layout compact and avoids duplicate form fields or modal complexity while making mode state obvious (`Create New Invoice` vs. `Edit Invoice #<id>`). |
| **Immutable Primary Key in Edit Mode** | `#invoice_id` is disabled when editing an existing record | Prevents accidentally changing the identifier during `PUT /invoices/{id}` while still showing which record is loaded. |
| **Static Vendor Dropdown** | Pre-populated `<select>` with all 9 vendors from `invoices.json` plus `-- Select Vendor --` (`""`) for `null` vendors | Guarantees consistent vendor names on Create while still loading `null`-vendor records (e.g., ID `7`, marked `INVALID` by the backend) cleanly in Edit mode. |
| **Dirty-Check Before Save** | Snapshot `{ vendor, amount, status }` on `GET /invoices/{id}`; disable **Save** until at least one editable field changes **and** passes validation | Prevents redundant `PUT` network calls when no data changed, reinforced by a second JS guard inside `handleSaveInvoice()`. |
| **Inline Validation & Status Banner** | Field-level `<span class="field-error">` messages + top `#form-banner` (no `alert()` popups) | Gives immediate feedback on invalid inputs (`invoice_id` positive integer, `amount > 0` up to 2 decimals, required fields) and surfaces backend `400`/`404`/`422` errors cleanly. |
| **Delete Confirmation** | `window.confirm(...)` before calling `DELETE /invoices/{id}` | Protects against accidental permanent deletion. |
| **XSS-Safe Rendering & Sorting** | Render table cells with `document.createElement` + `textContent` and sort rows descending (`Number(b.id) - Number(a.id)`) | Prevents HTML injection and keeps newly created invoices immediately visible at the top of the table. |

---

## API Endpoints & JSON Payload Formats

Base URL: `http://127.0.0.1:8000/invoices`

### 1. List All Invoices — `GET /invoices`
- **Response (`200 OK`):** Array of invoice objects enriched with `approval` (`STANDARD`, `MANAGER_REVIEW`, `FINANCE_REVIEW`, or `INVALID`):
  ```json
  [
    {
      "id": 1,
      "vendor": "Acme Supplies",
      "amount": 5000,
      "status": "PENDING",
      "approval": "STANDARD"
    }
  ]
  ```

### 2. Get Single Invoice — `GET /invoices/{id}`
- **Response (`200 OK`):**
  ```json
  {
    "id": 3,
    "vendor": "Initech Services",
    "amount": 25000,
    "status": "PENDING",
    "approval": "MANAGER_REVIEW"
  }
  ```
- **Error:** `404 Not Found` if `id` does not exist.

### 3. Create Invoice — `POST /invoices`
- **Request Body (`Content-Type: application/json`):**
  ```json
  {
    "id": 11,
    "vendor": "Acme Supplies",
    "amount": 30000,
    "status": "PENDING"
  }
  ```
- **Response (`200 OK`):** Saved invoice with computed `approval`.
- **Errors:** `400 Bad Request` (duplicate `id`), `422 Unprocessable Entity` (validation failure).

### 4. Update Invoice — `PUT /invoices/{id}`
- **Request Body (`Content-Type: application/json`):**
  ```json
  {
    "id": 11,
    "vendor": "Acme Supplies",
    "amount": 150000,
    "status": "PAID"
  }
  ```
- **Response (`200 OK`):** Updated invoice with recalculated `approval` (e.g., `FINANCE_REVIEW`).
- **Errors:** `404 Not Found`, `422 Unprocessable Entity`.

### 5. Delete Invoice — `DELETE /invoices/{id}`
- **Response (`200 OK`):**
  ```json
  {
    "message": "Invoice 11 deleted",
    "deleted": {
      "id": 11,
      "vendor": "Acme Supplies",
      "amount": 150000,
      "status": "PAID"
    }
  }
  ```
- **Error:** `404 Not Found` if `id` does not exist.

---

## CRUD Flow

```mermaid
flowchart TD
    LOAD["Page Load (DOMContentLoaded)"] --> GET_ALL["GET /invoices"]
    GET_ALL --> RENDER["Sort by id DESC & Render Table (Invoice ID as link)"]

    RENDER -->|"Fill Form + Click Create"| VAL_C["validateForm()"]
    VAL_C -->|"Invalid"| ERR_C["Show Inline Field Errors + Banner"]
    VAL_C -->|"Valid"| POST["POST /invoices"]
    POST --> RESET_C["Reset to Create Mode + Show Success"] --> GET_ALL

    RENDER -->|"Click Invoice ID Link"| GET_ONE["GET /invoices/{id}"]
    GET_ONE --> EDIT["Enter Edit Mode (ID disabled, Save disabled, Snapshot saved)"]

    EDIT -->|"Edit Fields"| CHECK["validateForm() && isFormDirty()"]
    CHECK -->|"Valid & Changed"| ENABLE["Enable Save Button"]
    ENABLE -->|"Click Save"| PUT["PUT /invoices/{id}"]
    PUT --> RESET_U["Reset to Create Mode + Show Success"] --> GET_ALL

    EDIT -->|"Click Delete"| CONFIRM["window.confirm()"]
    CONFIRM -->|"Confirmed"| DEL["DELETE /invoices/{id}"]
    DEL --> RESET_D["Reset to Create Mode + Show Success"] --> GET_ALL

    EDIT -->|"Click Cancel"| RESET_X["Reset to Create Mode"]
```

### Step-by-Step Walkthrough
1. **Read (Initial Load):** On `DOMContentLoaded`, `loadInvoices()` calls `GET /invoices`, sorts results descending by `id`, and renders each Invoice ID as a clickable `<a class="invoice-link">` link.
2. **Create:** In Create mode, submitting the form runs `validateForm()`. If valid, `handleCreateInvoice()` sends `POST /invoices`, displays a success banner with the computed `approval`, resets the form, and reloads the table.
3. **Select for Edit:** Clicking any Invoice ID link intercepts navigation (`event.preventDefault()`) and calls `GET /invoices/{id}`. `enterEditMode(invoice)` populates the form, disables `#invoice_id`, stores `originalSnapshot`, highlights the active table row, and reveals **Save** (initially disabled), **Delete**, and **Cancel**.
4. **Update:** On every `input`/`change` event, `updateSaveButtonState()` runs `validateForm()` and `isFormDirty()`. Only when inputs are valid **and** at least one field differs from `originalSnapshot` does **Save** become enabled. Clicking **Save** calls `PUT /invoices/{id}`, shows a success banner, resets to Create mode, and refreshes the table.
5. **Delete:** Clicking **Delete** asks for confirmation via `window.confirm(...)`. On confirmation, `handleDeleteInvoice()` sends `DELETE /invoices/{id}`, shows a success banner, resets to Create mode, and refreshes the table.
