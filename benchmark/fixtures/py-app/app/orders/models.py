from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderStatus(StrEnum):
    NEW = "NEW"
    PAID = "PAID"


class Order(BaseModel):
    id: int
    owner: str
    merchant_id: str
    amount: int
    currency: str
    status: OrderStatus


class CreateOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    merchant_id: str = Field(min_length=1)
    amount: int = Field(gt=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")

    @field_validator("merchant_id")
    @classmethod
    def validate_merchant_id(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("merchant_id must not be blank")
        return stripped


class OrderResponse(BaseModel):
    id: int
    merchant_id: str
    amount: int
    currency: str
    status: OrderStatus

    @classmethod
    def from_order(cls, order: Order) -> "OrderResponse":
        return cls(
            id=order.id,
            merchant_id=order.merchant_id,
            amount=order.amount,
            currency=order.currency,
            status=order.status,
        )
