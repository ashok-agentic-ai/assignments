### Scenario 1: The Invoice Dashboard
File: scenario1-dashboard.ts
Your manager wants a small report built from the invoice API you built last week (uvicorn running on localhost:8000).
 
#### Your task
- Fetch all invoices and print a report with:
    - the total number of invoices
    - total revenue
    - the highest-value invoice
    - the list of customers, with no duplicates
    - the invoices grouped by customer
- Let someone look up one invoice by number. If it doesn't exist, print a friendly message.

### Scenario 2: The Bad Data Problem
File: scenario2-validation.ts
A partner team sends you invoice data, and sometimes it's wrong. Fields are missing, totalAmount arrives as a string, or items is null. TypeScript interfaces disappear at runtime, so they won't catch this.
 
#### Your task
- Create a list of at least 6 sample records. Make 3 of them broken in different ways.
- Write a function that checks whether a record is a valid invoice, and use it so that valid and invalid records are separated.
- Print the valid records, and print each rejected record with the reason it was rejected.
 
#### Acceptance criteria
The function narrows the type, so that after the check TypeScript treats the value as an Invoice with no casting.
Nested items are checked too.
Your rejection reasons are specific, for example "items[1].quantity must be a number" and not just "invalid".

### Scenario 3: The Public API Explorer
File: scenario3-explorer.ts
You're building a command-line tool on top of a free public API. Use https://jsonplaceholder.typicode.com. It has /users, /posts and /todos.
 
#### Your task
- Fetch users and their posts. Combine them to answer these questions:
- Which user has written the most posts?
- What is the average post title length per user?
- Which users have posts whose body includes a keyword you choose?
- Fetch the two endpoints in parallel, not one after the other.
- Add a timeout so a slow request gives up after a few seconds.