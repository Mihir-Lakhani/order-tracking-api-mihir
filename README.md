# Order Tracking API - Mihir

BridgeLabz Project 2: a FastAPI service for managing orders, booking shipments
and tracking deliveries across multiple couriers.

The project will include input validation, API key authentication, consistent
errors, async courier requests and webhook updates. We will build it one
milestone at a time.

## Current stage

Base setup on `develop`. The FastAPI application and `/health` route have not
been implemented yet.

## Structure

```text
order-tracking-api-mihir/
    README.md
    pyproject.toml
    requirements-dev.txt
    .env.example
    .gitignore
    src/
        tracking_api/
            __init__.py
            main.py
```

`.venv/` contains this project's local Python environment and is ignored by Git.
More application files will be added when their milestones need them.

## Install

From the project root, with the virtual environment activated:

```powershell
python -m pip install -r requirements-dev.txt
```

This installs the project in editable mode, FastAPI with its standard extras
(including Uvicorn), and the Ruff, Black and mypy development tools.

## Checks

```powershell
python -m ruff check .
python -m black --check .
python -m mypy src
```

## First milestone

M01 will create the application in `src/tracking_api/main.py` and add
`GET /health`, returning `{"status": "ok", "version": "0.1.0"}`.

After the app is implemented, run it from the project root:

```powershell
python -m uvicorn tracking_api.main:app --reload
```

Then open `/health`, `/docs` and `/openapi.json` at `http://127.0.0.1:8000`.
