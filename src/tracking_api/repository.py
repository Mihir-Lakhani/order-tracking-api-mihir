from decimal import Decimal
from operator import truediv
from typing import Literal
from xml.dom import NOT_FOUND_ERR

from tracking_api.models import OrderStored, OrderCreate, OrderResponse

orders: dict[str, OrderStored] = {}


def save_order(
        order_id: str,
        order_req: OrderCreate
) -> OrderResponse:

    total_amount = Decimal(0)

    for item in order_req.items:
        total_amount += item.qty * item.unit_price

    new_order = OrderStored(
        order_id=order_id,
        customer_name=order_req.customer_name,
        address=order_req.address,
        items=order_req.items,
        total=total_amount,
        phone=order_req.phone,
        payment_mode=order_req.payment_mode,
        cod_amount=order_req.cod_amount
    )

    orders[order_id] = new_order

    return OrderResponse(
        order_id=order_id,
        status=new_order.status,
        total=total_amount
    )

def orderStored_to_orderResponse(
        order: OrderStored
) -> OrderResponse:

    return OrderResponse(
        order_id=order.order_id,
        status=order.status,
        total=order.total
    )

def get_order(
        order_id: str
) -> OrderStored | None:

    if order_id in orders:
        return orders[order_id]

    return None

def get_all(
        status: Literal["CREATED", "CANCELLED"] | None= None,
        limit: int= 10,
        offset: int= 0
) -> tuple[list[OrderStored], int]:


    status_filtered = [order for order in orders.values() if status is None or order.status == status]

    count = len(status_filtered)

    status_filtered = status_filtered[offset: offset+limit]

    return status_filtered, count

def delete_order(
        order_id: str
) -> Literal["DELETED", "COUlD_NOT_DELETE", "NOT_FOUND"]:

    if order_id not in orders:
        return "NOT_FOUND"

    if orders[order_id].status == "IN_TRANSIT":
        return "COUlD_NOT_DELETE"
    else:
        del orders[order_id]
        return "DELETED"