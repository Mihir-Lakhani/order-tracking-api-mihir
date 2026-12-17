import asyncio

import httpx

from tracking_api.models import (
    CourierTrackingFailure,
    CourierTrackingResult,
    OrderTrackingResponse,
)

COURIERS = ("swiftkart", "bluepost", "dashline")
COURIER_SERVER_URL = "http://127.0.0.1:8001"


async def _get_one_tracking_result(
    courier: str,
    order_id: str,
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    timeout: float,
) -> CourierTrackingResult:
    url = f"{COURIER_SERVER_URL}/couriers/{courier}/orders/{order_id}/tracking"

    async with semaphore:
        response = await client.get(url, timeout=timeout)

    response.raise_for_status()
    data = response.json()

    return CourierTrackingResult(
        courier=courier,
        status=data["status"],
        last_update=data["last_update"],
    )


def _failure_reason(error: Exception, timeout: float) -> str:
    if isinstance(error, httpx.TimeoutException):
        return f"timeout after {timeout:.1f}s"

    if isinstance(error, httpx.HTTPStatusError):
        return f"courier returned HTTP {error.response.status_code}"

    if isinstance(error, httpx.RequestError):
        return "courier unavailable"

    return "courier returned invalid tracking data"


async def get_tracking_from_couriers(
    order_id: str,
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    timeout: float,
) -> OrderTrackingResponse:
    outcomes = await asyncio.gather(
        *(
            _get_one_tracking_result(
                courier=courier,
                order_id=order_id,
                client=client,
                semaphore=semaphore,
                timeout=timeout,
            )
            for courier in COURIERS
        ),
        return_exceptions=True,
    )

    results: list[CourierTrackingResult] = []
    errors: list[CourierTrackingFailure] = []

    for courier, outcome in zip(COURIERS, outcomes, strict=True):
        if isinstance(outcome, BaseException):
            if not isinstance(outcome, Exception):
                raise outcome

            errors.append(
                CourierTrackingFailure(
                    courier=courier,
                    reason=_failure_reason(outcome, timeout),
                )
            )
        else:
            results.append(outcome)

    return OrderTrackingResponse(
        order_id=order_id,
        results=results,
        errors=errors,
        partial=bool(errors),
    )
