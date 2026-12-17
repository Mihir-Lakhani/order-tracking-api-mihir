from typing import Literal

from fastapi import FastAPI, Response, HTTPException, dependencies
from fastapi.params import Depends

from tracking_api import repository
from tracking_api.deps import require_api_key
from tracking_api.models import OrderCreate, OrderResponse, OrderStored
app = FastAPI()


@app.get("/health")
def show_health() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0"}

@app.post(
    "/v1/orders",
    status_code=201,
    response_model=OrderResponse,
    dependencies = [Depends(require_api_key)],
    responses={401: {"description": "Missing or invalid API key"}}
)
def post_order(
        order: OrderCreate,
        response: Response
) -> OrderResponse:

    order_id = "ORD" + str(100001 + len(repository.orders))

    response_obj = repository.save_order(order_id, order)

    response.headers["Location"] = f"/v1/orders/{response_obj.order_id}"

    return response_obj



@app.get(
    "/v1/orders/{order_id}",
    response_model=OrderStored
)
def get_order(
        order_id: str,
        response: Response
) -> OrderStored:

    order = repository.get_order(order_id)

    if order:
        response.status_code = 200

    else:
        raise HTTPException(status_code=404, detail="Order not found")

    return order

@app.get(
    "/v1/orders",
    response_model=list[OrderResponse]
)
def get_all(
        response: Response,
        status: Literal["CREATED", "CANCELLED"] | None = None,
        limit: int= 10,
        offset: int= 0
) -> list[OrderStored]:

    if limit<=0 or offset < 0:
        raise HTTPException(status_code=400, detail="limit cannot be less than or eq to 0 and offset cannot be less than 0 ")
    list_of_orders_and_count = repository.get_all(status, limit, offset)

    response.status_code = 200
    response.headers["X-Total-Count"]= str(list_of_orders_and_count[1])

    return list_of_orders_and_count[0]

@app.delete(
    "/v1/orders/{order_id}"
)
def delete_order(
        order_id: str,
) -> Response:

    deletion_status = repository.delete_order(order_id)

    if deletion_status == "NOT_FOUND":
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")

    elif deletion_status == "COULD_NOT_DELETE":
        raise HTTPException(status_code=409, detail=f"Too late to delete order {order_id}")

    else:
        return Response(status_code=204)