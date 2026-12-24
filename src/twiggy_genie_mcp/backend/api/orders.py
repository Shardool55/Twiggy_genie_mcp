from uuid import uuid4
from datetime import datetime,timedelta,timezone
from decimal import Decimal

from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..models.restaurant import Restaurant
from ..models.user import User
from ..models.cart import Cart,CartItem
from ..models.order import Order,OrderItem
from ..models.order_confirmation import OrderConfirmation
from ..core.security import get_current_user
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

DELIVERY_FEE=Decimal("30.00")
CONFIRMATION_EXPIRY_MINUTES=5

@router.post("/preview",response_model=OrderPreviewResponse)
def preview_order(
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    cart=db.query(Cart).filter(
        Cart.user_id==user.id,
        Cart.status=="active"
    ).first()

    if not cart or not cart.items:
        raise HTTPException(400,"Your cart is empty")

    items=[]
    subtotal=Decimal("0.00")

    for item in cart.items:
        price=Decimal(str(item.unit_price))
        item_subtotal=price*item.quantity
        subtotal+=item_subtotal

        items.append({
            "dish_id":item.dish_id,
            "dish_name":item.dish.name,
            "quantity":item.quantity,
            "unit_price":price,
            "subtotal": item_subtotal,
        })

    total=subtotal+DELIVERY_FEE

    expires_at=datetime.now(timezone.utc)+timedelta(
        minutes=CONFIRMATION_EXPIRY_MINUTES
    )

    confirmation_id=str(uuid4())

    snapshot={
        "restaurant_id":cart.restaurant_id,
        "items":
        [
            {
                "dish_id": item["dish_id"],
                "dish_name":item["dish_name"],
                "quantity":item["quantity"],
                "unit_price":str(item["unit_price"]),
                "subtotal":str(item["subtotal"])
            }
            for item in items
        ],
        "subtotal":str(subtotal),
        "delivery_fee":str(DELIVERY_FEE),
        "total":str(total),
    }


    confirmation=OrderConfirmation(
        id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        cart_snapshot=snapshot,
        expires_at=expires_at,
    )

    db.add(confirmation)
    db.commit()

    return OrderPreviewResponse(
        confirmation_id=confirmation_id,
        expires_at=expires_at,
        restaurant_id=cart.restaurant_id,
        items=items,
        subtotal=subtotal,
        delivery_fee=DELIVERY_FEE,
        total=total,
    )

