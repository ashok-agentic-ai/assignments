 uvicorn invoice_api:app --port 8001 --reload


 Babu Manickam 06-12-2026 04:43 PM • Activity Goal:

Build read api using FASTAPI library

1) create requirements.txt inside main/root folder of the project

uvicorn
fastapi
requests

2) open the terminal (switch to .venv) - move back to root folder
run the command: pip install -r requirements.txt
note: see the installed libraries inside .venv (lib)rary folder

3) create a new .py file (name it meaningfully) >> read_csv_expose_api.py

write a logic to create @app.get call to read the invoices from csv and return as json

- 2 functions (one for api and other for csv)

4) open the terminal and run with uvicorn server

uvicorn filename:app --port 8001 --reload

5) open the swagger document (http://localhost:8001/docs)
execute the get call 

Additional activity

add another get to find a specific invoice.

Write api

    {
        "invoice_id": "INV-101",
        "vendor_name": "ABC Ltd",
        "amount": "85000",
        "status": "PENDING"
    }

Activity 1:

Create a new invoice with same pattern using post
Confirm the .csv is appended with new recorded
return the completed invoices including the new one 

Activity 2:

Delete an existing invoice using invoice_id
return 200 status code if deleted else 404 with response message in detail
