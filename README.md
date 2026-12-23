# Papiprints

A small web app for campus printing. Students send print orders and see what they cost; staff see the queue and mark orders done.

Built with Python, FastAPI, SQLModel and SQLite, with a plain HTML and JavaScript page served by the same app.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set ADMIN_KEY=choose-a-long-key # PowerShell: $env:ADMIN_KEY="..."   macOS/Linux: export ADMIN_KEY=...
uvicorn main:app --reload
```

Open http://127.0.0.1:8000 for the app, or http://127.0.0.1:8000/docs for the API.

## API

| Method | Path | Who | What it does |
|---|---|---|---|
| GET | /prices | anyone | price per page |
| POST | /orders | anyone | new order; the server works out the cost |
| GET | /orders/{id} | anyone with the order ID | one order |
| GET | /users/{user_id}/orders | anyone with the student ID | that student's orders |
| GET | /orders | staff (`X-Admin-Key`) | all orders |
| PATCH | /orders/{id}/status | staff (`X-Admin-Key`) | `pending` or `completed` |

Prices per page: black and white PHP 2, colored PHP 5, photo paper PHP 20.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Known limits

- Students have no password, so anyone who knows a student ID can see its orders.
- Staff share one admin key.
- Only the file name is recorded; files are not uploaded.
- No payments.
