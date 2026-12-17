import asyncio
import hashlib
import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Annotated, Literal
from uuid import uuid4

import httpx
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
)
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response as StarletteResponse

from tracking_api.config import Settings, get_settings
from tracking_api.couriers import get_tracking_from_couriers
from tracking_api.deps import (
    get_courier_semaphore,
    get_http_client,
    get_repository,
    require_api_key,
)
from tracking_api.errors import register_exception_handlers
from tracking_api.models import (
    OrderCreate,
    OrderResponse,
    OrderStored,
    OrderTrackingResponse,
    WebhookEvent,
)
from tracking_api.repository import OrderRepository
from tracking_api.request_context import request_id_context

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with httpx.AsyncClient() as client:
        app.state.http_client = client
        app.state.courier_semaphore = asyncio.Semaphore(3)
        yield


app = FastAPI(lifespan=lifespan)
register_exception_handlers(app)


@app.middleware("http")
async def add_request_metadata(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> StarletteResponse:
    request_id = request.headers.get("X-Request-ID") or f"req-{uuid4().hex[:8]}"
    context_token = request_id_context.set(request_id)
    started_at = perf_counter()

    try:
        response = await call_next(request)
        elapsed_ms = (perf_counter() - started_at) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-ms"] = f"{elapsed_ms:.2f}"
        logger.info(
            "request_id=%s %s %s %s %.2fms",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response
    finally:
        request_id_context.reset(context_token)


api_router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(require_api_key)],
    responses={401: {"description": "Missing or invalid API key"}},
)


@app.get("/health")
def show_health() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0"}


@app.get("/ready")
def show_ready() -> dict[str, str]:
    return {"status": "ready"}


@api_router.post(
    "/orders",
    status_code=201,
    response_model=OrderResponse,
)
def post_order(
    order: OrderCreate,
    response: Response,
    repository: Annotated[OrderRepository, Depends(get_repository)],
) -> OrderResponse:
    created_order = repository.create_order(order)
    response.headers["Location"] = f"/v1/orders/{created_order.order_id}"
    return created_order


@api_router.get(
    "/orders/{order_id}/tracking",
    response_model=OrderTrackingResponse,
)
async def get_order_tracking(
    order_id: str,
    response: Response,
    repository: Annotated[OrderRepository, Depends(get_repository)],
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
    semaphore: Annotated[asyncio.Semaphore, Depends(get_courier_semaphore)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> OrderTrackingResponse:
    repository.get_order(order_id)

    tracking = await get_tracking_from_couriers(
        order_id=order_id,
        client=client,
        semaphore=semaphore,
        timeout=settings.courier_timeout_seconds,
    )

    if tracking.partial:
        response.headers["X-Partial-Result"] = "true"

    return tracking


@api_router.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
)
def get_order(
    order_id: str,
    repository: Annotated[OrderRepository, Depends(get_repository)],
) -> OrderStored:
    return repository.get_order(order_id)


@api_router.get(
    "/orders",
    response_model=list[OrderResponse],
)
def get_all_orders(
    response: Response,
    repository: Annotated[OrderRepository, Depends(get_repository)],
    status: Literal["CREATED", "CANCELLED"] | None = None,
    limit: Annotated[int, Query(gt=0)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[OrderStored]:
    orders, total_count = repository.get_all(status, limit, offset)
    response.headers["X-Total-Count"] = str(total_count)
    return orders


@api_router.delete(
    "/orders/{order_id}",
    status_code=204,
)
def delete_order(
    order_id: str,
    repository: Annotated[OrderRepository, Depends(get_repository)],
) -> Response:
    repository.delete_order(order_id)
    return Response(status_code=204)


@api_router.post("/webhooks/courier", status_code=202)
async def receive_courier_webhook(
    event: WebhookEvent,
    background_tasks: BackgroundTasks,
    request: Request,
    repository: Annotated[OrderRepository, Depends(get_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
    x_signature: Annotated[str | None, Header(alias="X-Signature")] = None,
) -> dict[str, bool]:
    if settings.webhook_secret is None:
        raise HTTPException(status_code=500, detail="Webhook secret is not configured")

    signature = x_signature or ""
    expected_signature = (
        "sha256="
        + hmac.new(
            settings.webhook_secret.encode(),
            await request.body(),
            hashlib.sha256,
        ).hexdigest()
    )

    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if not repository.claim_webhook_event(event.event_id):
        return {"accepted": True, "duplicate": True}

    background_tasks.add_task(repository.update_status_by_awb, event)
    return {"accepted": True}


app.include_router(api_router)
