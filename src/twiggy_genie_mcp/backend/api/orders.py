from datetime import datetime,timezone

from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..models.user import User
from ..models.order import Order
from ..core.security import get_current_user
from ..services import orders as order_service
from ..services.order_simulator import minutes_remaining
from ..schemas.order import(
    OrderPreviewResponse,
    OrderItemResponse,
    OrderResponse,
    PlaceOrderRequest
)

router=APIRouter(
    prefix="/orders",
    tags=["Orders"]
)

def build_order_response(order:Order):
    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        status=order.status,
        items=[
            OrderItemResponse(
                dish_id=item.dish_id,
                dish_name=item.dish_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.unit_price*item.quantity,
            )
            for item in order.items
        ],
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total=order.total,
        delivery_address=order.delivery_address,
        created_at=order.created_at,
        minutes_remaining=minutes_remaining(order,datetime.now(timezone.utc)),
        history=order.events,
    )

@router.post("/preview",response_model=OrderPreviewResponse)
def preview_order(
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    return order_service.preview_order(db,user)

@router.post("/place",response_model=OrderResponse)
def place_order(
    payload: PlaceOrderRequest,
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    return build_order_response(
        order_service.place_order(
            db,user,payload.confirmation_id,payload.acknowledge_high_value
        )
    )

@router.get("/{order_id}",response_model=OrderResponse)
def track_order(
    order_id:str,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    return build_order_response(order_service.get_order(db,user,order_id))

@router.post("/{order_id}/cancel",response_model=OrderResponse)
def cancel_order(
    order_id:str,
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    return build_order_response(order_service.cancel_order(db,user,order_id))

@router.post("/{order_id}/advance",response_model=OrderResponse)
def advance_order(
    order_id:str,
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    return build_order_response(order_service.advance_order(db,user,order_id))
