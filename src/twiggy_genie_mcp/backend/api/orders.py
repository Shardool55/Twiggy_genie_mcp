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
from ..services.order_simulator import advance_order_status
from ..services.eta import eta_minutes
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

    restaurant=db.get(Restaurant,cart.restaurant_id)
    slowest_prep=max(item.dish.prep_minutes for item in cart.items)
    eta=eta_minutes(slowest_prep,restaurant,user)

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
        "eta_minutes":eta,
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
        eta_minutes=eta,
    )

@router.post("/place",response_model=OrderResponse)
def place_order(
    payload: PlaceOrderRequest,
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    #locking confirmation row so no simultaneous reuse
    confirmation=(
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.id==payload.confirmation_id,
            OrderConfirmation.user_id==user.id,
        )
        .with_for_update()
        .first()
    )

    if not confirmation:
        raise HTTPException(404,"Invalid confirmation ID")

    if confirmation.used_at is not None:
        raise HTTPException(400,"This confirmation ID has already been used")

    expires_at=confirmation.expires_at

    #time handle
    if expires_at.tzinfo is None:
        expires_at=expires_at.replace(tzinfo=timezone.utc)

    if expires_at<=datetime.now(timezone.utc):
        raise HTTPException(400,"Confirmation has expired. Preview your order again")

    snapshot=confirmation.cart_snapshot

    restaurant=db.query(Restaurant).filter(
        Restaurant.id==snapshot["restaurant_id"]
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400,"This restaurant is currently closed")

    subtotal=Decimal(snapshot["subtotal"])
    delivery_fee=Decimal(snapshot["delivery_fee"])
    total=Decimal(snapshot["total"])

    order=Order(
        user_id=user.id,
        restaurant_id=snapshot["restaurant_id"],
        status="PLACED",
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total=total,
        delivery_address=user.address,
    )

    db.add(order)
    db.flush()

    response_items=[]

    for item in snapshot["items"]:
        quantity=item["quantity"]
        unit_price=Decimal(item["unit_price"])
        item_subtotal=Decimal(item["subtotal"])

        order_item=OrderItem(
            order_id=order.id,
            dish_id=item["dish_id"],
            dish_name=item["dish_name"],
            quantity=quantity,
            unit_price=unit_price,
        )
        db.add(order_item)

        response_items.append(
            OrderItemResponse(
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                quantity=quantity,
                unit_price=unit_price,
                subtotal=item_subtotal,
            )
        )

        confirmation.used_at=datetime.now(timezone.utc)

        if confirmation.cart_id:
            db.query(CartItem).filter(
                CartItem.cart_id==confirmation.cart_id
            ).delete(synchronize_session=False)

        db.commit()
        db.refresh(order)

        return OrderResponse(
            id=order.id,
            restaurant_id=order.restaurant_id,
            status=order.status,
            items=response_items,
            subtotal=order.subtotal,
            delivery_fee=order.delivery_fee,
            total=order.total,
            delivery_address=order.delivery_address,
            created_At=order.created_at,
        )

@router.get("/{order_id}",response_model=OrderResponse)
def track_order(
    order_id:str,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user,)
):
    order=db.query(Order).filter(
        Order.id==order_id,
        Order.user_id==user.id,
    ).first()

    if not order:
        raise HTTPException(404,"Order not found")

    items=[
        {
            "dish_id":item.dish_id,
            "dish_name": item.dish_name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "subtotal": item.unit_price * item.quantity,
        }
        for item in order.items
    ]

    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        status=order.status,
        items=items,
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total=order.total,
        delivery_address=order.delivery_address,
        created_At=order.created_at,
    )

@router.post("/{order_id}/cancel",response_model=OrderResponse)
def cancel_order(
    order_id:str,
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    order=db.query(Order).filter(
        Order.id==order_id,
        Order.user_id==user.id,
    ).first()

    if not order:
        raise HTTPException(404,"Order not found")

    if order.status not in ["PLACED","ACCEPTED"]:
        raise HTTPException(400,"Order cannot be cancelled at this stage")

    order.status="CANCELLED"
    db.commit()
    db.refresh(order)

    items=[
        {
            "dish_id": item.dish_id,
            "dish_name":item.dish_name,
            "quantity":item.quantity,
            "unit_price":item.unit_price,
            "subtotal":item.unit_price*item.quantity,
        }
        for item in order.items
    ]

    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        status=order.status,
        items=items,
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total=order.total,
        delivery_address=order.delivery_address,
        created_At=order.created_at,
    )

@router.post("/{order_id}/advance",response_model=OrderResponse)
def advance_order(
    order_id:str,
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    order=db.query(Order).filter(
        Order.id==order_id,
        Order.user_id==user.id,
    ).first()

    if not order:
        raise HTTPException(404,"Order not found")

    previous_status=order.status
    advance_order_status(order)

    if order.status==previous_status:
        raise HTTPException(400,"Order cannot advance further")

    db.commit()
    db.refresh(order)

    items=[
        {
            "dish_id":item.dish_id,
            "dish_name":item.dish_name,
            "quantity":item.quantity,
            "unit_price":item.unit_price,
            "subtotal":item.unit_price* item.quantity,
        }
        for item in order.items
    ]

    return OrderResponse(
        id=order_id,
        restaurant_id=order.restaurant_id,
        status=order.status,
        items=items,
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        total=order.total,
        delivery_address=order.delivery_address,
        created_At=order.created_at,
    )