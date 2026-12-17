# Order Tracking API - Mihir

BridgeLabz Project 2: a FastAPI service for managing orders, booking shipments
and tracking deliveries across multiple couriers.

The project will include input validation, API key authentication, consistent
errors, async courier requests and webhook updates. We will build it one
milestone at a time.

## Current stage

M10 adds request IDs, request timing headers, readiness, and a non-root Docker
image. M09's test milestone was intentionally skipped.

## Structure

```text
order-tracking-api-mihir/
    README.md
    Dockerfile
    pyproject.toml
    requirements-dev.txt
    .env.example
    .gitignore
    fake_couriers/
        app.py
    src/
        tracking_api/
            __init__.py
            config.py
            couriers.py
            deps.py
            errors.py
            main.py
            models.py
            repository.py
            request_context.py
```

`.venv/` contains this project's local Python environment and is ignored by Git.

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

## Run the service

With the virtual environment active, run from the project root:

```powershell
$env:API_KEYS = '["key-123"]'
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

## M10: Request IDs and Docker

Every response includes `X-Request-ID` and `X-Process-Time-ms`. The service
uses an incoming `X-Request-ID` when present, otherwise it creates one. Error
responses include that ID, and the request log line records it. `/health` is
the liveness route and `/ready` is the readiness route.

Build and run the service as a non-root user inside Docker:

```powershell
docker build -t order-tracking-api .
docker run --rm -p 8000:8000 --env-file .env order-tracking-api
```

Then visit `http://127.0.0.1:8000/ready`.
