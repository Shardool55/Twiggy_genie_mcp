from datetime import datetime,timedelta,timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.cart import Cart
from ..models.order import Order,OrderItem
from ..models.order_confirmation import OrderConfirmation
from ..models.restaurant import Restaurant
from ..models.user import User
from .cart import cart_lines,cart_total,get_active_cart,lock_user
from .errors import ServiceError,not_found
from .eta import eta_minutes
from .guardrails import check_dish_allowed,check_restaurant_open
from .order_simulator import advance_order_status,set_status,sync_order_status

DELIVERY_FEE=Decimal("0.00")
HIGH_VALUE_LIMIT=Decimal("2000")
CONFIRMATION_EXPIRY_MINUTES=5


def check_cart_is_safe(db:Session,user:User,cart:Cart)->Restaurant:
    """Runs at preview and again at place, because things can change in between."""
    restaurant=db.get(Restaurant,cart.restaurant_id,populate_existing=True)
    check_restaurant_open(restaurant)

    for item in cart.items:
        check_dish_allowed(user,item.dish)

    return restaurant


def slowest_prep(cart:Cart)->int:
    """The order leaves when its slowest dish is ready."""
    return max(item.dish.prep_minutes for item in cart.items)


def make_snapshot(cart:Cart)->dict:
    """What the user is agreeing to. Stored as JSON, so money becomes text."""
    total=cart_total(cart)+DELIVERY_FEE

    return {
        "restaurant_id":cart.restaurant_id,
        "items":[
            {
                **line,
                "unit_price":str(line["unit_price"]),
                "subtotal":str(line["subtotal"]),
            }
            for line in cart_lines(cart)
        ],
        "subtotal":str(cart_total(cart)),
        "delivery_fee":str(DELIVERY_FEE),
        "total":str(total),
    }


def preview_order(db:Session,user:User)->dict:
    lock_user(db,user)
    cart=get_active_cart(db,user)

    if not cart or not cart.items:
        raise ServiceError("CART_EMPTY","Your cart is empty","Add a dish first")

    restaurant=check_cart_is_safe(db,user,cart)
    snapshot=make_snapshot(cart)
    total=Decimal(snapshot["total"])

    confirmation=OrderConfirmation(
        user_id=user.id,
        cart_id=cart.id,
        cart_snapshot=snapshot,
        expires_at=datetime.now(timezone.utc)+timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES),
    )
    db.add(confirmation)
    db.commit()

    return {
        **snapshot,
        "restaurant_name":restaurant.name,
        "confirmation_id":confirmation.id,
        "expires_at":confirmation.expires_at,
        "eta_minutes":eta_minutes(slowest_prep(cart),restaurant,user),
        "requires_high_value_ack":total>HIGH_VALUE_LIMIT,
        "budget":user.budget,
        "over_budget":total>user.budget,
        "over_by":max(total-user.budget,Decimal("0")),
    }


def place_order(
    db:Session,
    user:User,
    confirmation_id:str,
    acknowledge_high_value:bool=False,
)->Order:
    #the lock means a double click cannot create two orders
    lock_user(db,user)

    confirmation=db.scalar(
        select(OrderConfirmation).where(
            OrderConfirmation.id==confirmation_id,
            OrderConfirmation.user_id==user.id,
        )
    )
    preview_again="Call preview_order again and ask the user to confirm"

    if not confirmation:
        raise ServiceError(
            "CONFIRMATION_INVALID","Invalid confirmation ID",preview_again,status=404
        )

    if confirmation.used_at is not None:
        raise ServiceError(
            "CONFIRMATION_USED","This confirmation ID has already been used",preview_again
        )

    if confirmation.expires_at<=datetime.now(timezone.utc):
        raise ServiceError(
            "CONFIRMATION_EXPIRED","This confirmation has expired",preview_again
        )

    cart=get_active_cart(db,user)
    snapshot=confirmation.cart_snapshot

    if not cart or make_snapshot(cart)!=snapshot:
        raise ServiceError(
            "CART_CHANGED","Your cart changed after the preview",preview_again,status=409
        )

    restaurant=check_cart_is_safe(db,user,cart)

    if Decimal(snapshot["total"])>HIGH_VALUE_LIMIT and not acknowledge_high_value:
        raise ServiceError(
            "HIGH_VALUE_ACK_REQUIRED",
            f"This order is ₹{snapshot['total']}, above ₹{HIGH_VALUE_LIMIT}",
            "Ask the user again, then retry with acknowledge_high_value=true",
            status=409,
        )

    now=datetime.now(timezone.utc)
    prep=slowest_prep(cart)

    order=Order(
        user_id=user.id,
        restaurant_id=snapshot["restaurant_id"],
        created_at=now,
        prep_minutes=prep,
        eta_minutes=eta_minutes(prep,restaurant,user),
        subtotal=Decimal(snapshot["subtotal"]),
        delivery_fee=Decimal(snapshot["delivery_fee"]),
        total=Decimal(snapshot["total"]),
        delivery_address=user.address,
        items=[
            OrderItem(
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                quantity=item["quantity"],
                unit_price=Decimal(item["unit_price"]),
            )
            for item in snapshot["items"]
        ],
    )
    set_status(order,"PLACED",now)
    db.add(order)

    confirmation.used_at=now
    cart.items.clear()

    #order, used confirmation and empty cart are saved together or not at all
    db.commit()
    db.refresh(order)
    return order


def load_order(db:Session,user:User,order_id:str | None)->Order:
    """Finds the user's own order and brings its status up to date."""
    lock_user(db,user)

    stmt=(
        select(Order)
        .where(Order.user_id==user.id)
        .order_by(Order.created_at.desc())
        .limit(1)
    )

    if order_id is not None:
        stmt=stmt.where(Order.id==order_id)

    order=db.scalar(stmt)

    if not order:
        raise not_found("Order")

    sync_order_status(order,datetime.now(timezone.utc))
    return order


def get_order(db:Session,user:User,order_id:str | None=None)->Order:
    order=load_order(db,user,order_id)
    db.commit()
    return order


def cancel_order(db:Session,user:User,order_id:str)->Order:
    order=load_order(db,user,order_id)

    if order.status not in ("PLACED","ACCEPTED"):
        raise ServiceError("CANCEL_NOT_ALLOWED","Order cannot be cancelled at this stage")

    set_status(order,"CANCELLED",datetime.now(timezone.utc))
    db.commit()
    return order


def advance_order(db:Session,user:User,order_id:str)->Order:
    order=load_order(db,user,order_id)

    if not advance_order_status(order,datetime.now(timezone.utc)):
        raise ServiceError("CANNOT_ADVANCE","Order cannot advance further")

    db.commit()
    return order
