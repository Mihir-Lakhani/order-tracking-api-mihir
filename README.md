# Order Tracking API - Mihir

BridgeLabz Project 2: a FastAPI service for managing orders, booking shipments
and tracking deliveries across multiple couriers.

The project will include input validation, API key authentication, consistent
errors, async courier requests and webhook updates. We will build it one
milestone at a time.

## Current stage

M07 adds a local fake courier service and records the effect of blocking the
event loop while tracking requests are in flight. The API and fake courier
service run as separate local servers.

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

## M07: Fake couriers and async comparison

Start the fake courier service from the project root in one terminal:

```powershell
$env:FAKE_COURIER_FAILURE_RATE = "0.1"
python -m uvicorn fake_couriers.app:app --port 8001
```

The fake service has `/health` and `/couriers/{courier}/orders/{order_id}/tracking`
routes. The default courier delays are 0.6, 0.7 and 0.5 seconds. Set
`FAKE_COURIER_DELAY_SECONDS` to use one delay for all couriers, and set
`FAKE_COURIER_FAILURE_RATE` from 0 to 1 to simulate failures.

In another terminal, start the order API:

```powershell
$env:API_KEYS = '["key-123"]'
python -m uvicorn tracking_api.main:app --app-dir src --reload
```

With 20 tracking requests in flight, a `/health` request took about 14,935 ms
when synchronous `requests` calls ran inside the async route, 23 ms when those
calls ran with `asyncio.to_thread`, and 23 ms with the final `httpx.AsyncClient`
implementation. These are single measurements from this machine; timings vary.

## M08: Signed courier webhooks

Copy `.env.example` to `.env` and set local `API_KEYS` and `WEBHOOK_SECRET`
values. The webhook route checks both the API key used by the `/v1` router and
the courier signature. The signature is `sha256=` followed by the HMAC-SHA256
hex digest of the exact raw JSON body.

Orders may include an optional `awb` when they are created. The webhook uses
that value to find the order and update its status in a background task. A
valid repeated `event_id` is accepted with `duplicate: true`; a bad signature
returns 401 and an unrecognized status returns 422.
