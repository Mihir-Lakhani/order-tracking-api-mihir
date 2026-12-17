from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator


class Address(BaseModel):

    line1: Annotated[str, Field(min_length=3, max_length=120)]
    city: Annotated[str, Field(min_length=2)]
    pincode: Annotated[str, Field(pattern=r"^[1-9][0-9]{5}$")]


# try:
#     test = Address(line1="Mohan Colony", city="Banswara", pincode="327001")
# except ValidationError as error:
#     print(error)


class OrderItem(BaseModel):
    sku: str
    qty: Annotated[int, Field(gt=0, le=20)]
    unit_price: Annotated[Decimal, Field(gt=0, decimal_places=2)]


class OrderCreate(BaseModel):
    customer_name: Annotated[str, Field(min_length=2, max_length=60)]
    phone: Annotated[str, Field(pattern=r"^[6-9][0-9]{9}$")]
    awb: str | None = None

    address: Address
    items: Annotated[list[OrderItem], Field(min_length=1)]

    payment_mode: Literal["PREPAID", "COD"]
    cod_amount: Decimal | None = None

    @model_validator(mode="after")
    def check_payment(self) -> "OrderCreate":
        if self.payment_mode == "COD":
            if self.cod_amount is None:
                raise ValueError("cod_amount is required for COD")

            total = Decimal(0)
            for item in self.items:
                total += item.qty * item.unit_price

            if self.cod_amount != total:
                raise ValueError("cod_amount must equal the order total")

        elif "cod_amount" in self.model_fields_set:
            raise ValueError("Do not send cod_amount for PREPAID")

        return self


class OrderStored(BaseModel):

    order_id: str
    awb: str | None = None
    customer_name: str
    address: Address
    items: list[OrderItem]
    total: Decimal
    status: str = "CREATED"
    phone: str
    payment_mode: Literal["PREPAID", "COD"]
    cod_amount: Decimal | None = None


class OrderResponse(BaseModel):

    order_id: str
    status: str = "CREATED"
    total: Decimal


class CourierTrackingResult(BaseModel):
    courier: str
    status: str
    last_update: datetime


class CourierTrackingFailure(BaseModel):
    courier: str
    reason: str


class OrderTrackingResponse(BaseModel):
    order_id: str
    results: list[CourierTrackingResult]
    errors: list[CourierTrackingFailure]
    partial: bool


class WebhookEvent(BaseModel):
    event_id: str
    awb: str
    status: Literal[
        "PICKED_UP",
        "IN_TRANSIT",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
        "FAILED",
    ]
    occurred_at: datetime
