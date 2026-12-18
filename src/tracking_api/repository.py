from decimal import Decimal
from typing import Literal

from tracking_api.errors import InvalidOrderState, OrderNotFound
from tracking_api.models import OrderCreate, OrderResponse, OrderStored, WebhookEvent


class OrderRepository:
    def __init__(self) -> None:
        self.orders: dict[str, OrderStored] = {}
        self.processed_event_ids: set[str] = set()
        self._next_order_number = 100001

    def create_order(self, order_req: OrderCreate) -> OrderResponse:
        order_id = f"ORD{self._next_order_number}"
        self._next_order_number += 1

        total_amount = Decimal(0)
        for item in order_req.items:
            total_amount += item.qty * item.unit_price

        new_order = OrderStored(
            order_id=order_id,
            awb=order_req.awb,
            customer_name=order_req.customer_name,
            address=order_req.address,
            items=order_req.items,
            total=total_amount,
            phone=order_req.phone,
            payment_mode=order_req.payment_mode,
            cod_amount=order_req.cod_amount,
        )
        self.orders[order_id] = new_order

        return OrderResponse(
            order_id=order_id,
            status=new_order.status,
            total=new_order.total,
        )


    def check_if_awb_exists(self, event: WebhookEvent) -> None:
        for order in self.orders.values():
            if order.awb == event.awb:
                return
        raise OrderNotFound(event.awb)

    def claim_webhook_event(self, event: WebhookEvent) -> bool:
        self.check_if_awb_exists(event)
        if event.event_id in self.processed_event_ids:
            return False
        self.processed_event_ids.add(event.event_id)
        return True

    def update_status_by_awb(self, event: WebhookEvent) -> None:
        for order in self.orders.values():
            if order.awb == event.awb:
                order.status = event.status
                return

    def get_order(self, order_id: str) -> OrderStored:
        order = self.orders.get(order_id)
        if order is None:
            raise OrderNotFound(order_id)
        return order

    def get_all(
        self,
        status: Literal["CREATED", "CANCELLED"] | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[OrderStored], int]:
        matching_orders = [
            order
            for order in self.orders.values()
            if status is None or order.status == status
        ]
        total_count = len(matching_orders)
        page = matching_orders[offset : offset + limit]
        return page, total_count

    def delete_order(self, order_id: str) -> None:
        order = self.orders.get(order_id)
        if order is None:
            raise OrderNotFound(order_id)

        if order.status == "IN_TRANSIT":
            raise InvalidOrderState(order_id, order.status)

        del self.orders[order_id]
