from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.orders.models import CreateOrderRequest, OrderResponse
from app.orders.repository import OrderRepository

router = APIRouter(prefix="/orders", tags=["orders"])


def get_current_user(
    x_user: Annotated[str | None, Header(alias="X-User")] = None,
) -> str:
    if x_user is None or not x_user.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="unauthorized",
        )
    return x_user.strip()


def get_order_repository(request: Request) -> OrderRepository:
    return request.app.state.order_repo


@router.get("", response_model=list[OrderResponse])
def list_orders(
    user: Annotated[str, Depends(get_current_user)],
    repo: Annotated[OrderRepository, Depends(get_order_repository)],
) -> list[OrderResponse]:
    orders = repo.list_by_owner(user)
    return [OrderResponse.from_order(order) for order in orders]


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: CreateOrderRequest,
    user: Annotated[str, Depends(get_current_user)],
    repo: Annotated[OrderRepository, Depends(get_order_repository)],
) -> OrderResponse:
    created = repo.create(
        owner=user,
        merchant_id=payload.merchant_id,
        amount=payload.amount,
        currency=payload.currency,
    )
    return OrderResponse.from_order(created)
