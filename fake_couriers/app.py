import asyncio
import os
import random
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Fake Courier Service")

COURIER_DELAYS = {
    "swiftkart": 0.6,
    "bluepost": 0.7,
    "dashline": 0.5,
}
COURIER_FAILURE_RATE = float(os.getenv("FAKE_COURIER_FAILURE_RATE", "0"))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/couriers/{courier}/orders/{order_id}/tracking")
async def get_tracking(courier: str, order_id: str) -> dict[str, str]:
    if courier not in COURIER_DELAYS:
        raise HTTPException(status_code=404, detail="Courier not found")

    default_delay = str(COURIER_DELAYS[courier])
    delay = float(os.getenv("FAKE_COURIER_DELAY_SECONDS", default_delay))
    await asyncio.sleep(delay)

    if random.random() < COURIER_FAILURE_RATE:
        raise HTTPException(status_code=503, detail="Simulated courier failure")

    return {
        "status": "IN_TRANSIT",
        "last_update": datetime.now(UTC).isoformat(),
    }
