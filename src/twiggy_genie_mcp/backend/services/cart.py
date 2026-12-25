from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session,selectinload

from ..models.cart import Cart,CartItem
from ..models.dish import Dish
from ..models.restaurant import Restaurant
from ..models.user import User
from .errors import ServiceError,not_found
from .guardrails import check_dish_allowed,check_restaurant_open

MAX_QUANTITY=20


def lock_user(db:Session,user:User):
    """Cart and order changes for one user run one at a time, until commit."""
    db.execute(
        select(User)
        .where(User.id==user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one()


def get_active_cart(db:Session,user:User)->Cart | None:
    return db.scalar(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.dish))
        .where(Cart.user_id==user.id,Cart.status=="active")
        .execution_options(populate_existing=True)
    )


def cart_lines(cart:Cart)->list[dict]:
    lines=[]

    for item in sorted(cart.items,key=lambda item:item.dish_id):
        price=Decimal(str(item.unit_price))
        lines.append({
            "dish_id":item.dish_id,
            "dish_name":item.dish.name,
            "quantity":item.quantity,
            "unit_price":price,
            "subtotal":price*item.quantity,
        })

    return lines


def cart_total(cart:Cart)->Decimal:
    return sum((line["subtotal"] for line in cart_lines(cart)),Decimal("0.00"))


def check_quantity(quantity:int):
    if not 1<=quantity<=MAX_QUANTITY:
        raise ServiceError(
            "INVALID_QUANTITY",f"Quantity per dish must be between 1 and {MAX_QUANTITY}"
        )


def view_cart(db:Session,user:User)->Cart:
    cart=get_active_cart(db,user)

    if not cart:
        raise ServiceError("CART_EMPTY","Your cart is empty",status=404)

    return cart


def add_item(
    db:Session,
    user:User,
    dish_id:str,
    quantity:int=1,
    *,
    replace_cart:bool=False,
    exclude_allergens:list[str] | None=None,
)->Cart:
    check_quantity(quantity)
    lock_user(db,user)

    dish=db.get(Dish,dish_id)

    if not dish:
        raise not_found("Dish")

    restaurant=db.get(Restaurant,dish.restaurant_id)
    check_restaurant_open(restaurant)
    check_dish_allowed(user,dish,exclude_allergens)

    cart=get_active_cart(db,user)

    if not cart:
        cart=Cart(user_id=user.id,restaurant_id=restaurant.id,status="active")
        db.add(cart)

    elif cart.restaurant_id!=restaurant.id:
        if cart.items and not replace_cart:
            raise ServiceError(
                "CART_RESTAURANT_MISMATCH",
                "Your cart contains items from another restaurant",
                "Ask the user first, then retry with replace_cart=true",
                status=409,
            )
        cart.items.clear()
        cart.restaurant_id=restaurant.id

    item=next((item for item in cart.items if item.dish_id==dish.id),None)

    if item:
        check_quantity(item.quantity+quantity)
        item.quantity+=quantity
    else:
        cart.items.append(
            CartItem(dish_id=dish.id,quantity=quantity,unit_price=float(dish.price))
        )

    db.commit()
    return get_active_cart(db,user)


def find_item(cart:Cart | None,item_id:str)->CartItem:
    for item in cart.items if cart else []:
        if item_id in (item.id,item.dish_id):
            return item

    raise not_found("Cart item")


def update_item(db:Session,user:User,item_id:str,quantity:int)->Cart:
    check_quantity(quantity)
    lock_user(db,user)

    find_item(get_active_cart(db,user),item_id).quantity=quantity

    db.commit()
    return get_active_cart(db,user)


def remove_item(db:Session,user:User,item_id:str)->Cart:
    lock_user(db,user)

    cart=get_active_cart(db,user)
    item=find_item(cart,item_id)
    cart.items.remove(item)

    db.commit()
    return get_active_cart(db,user)


def clear_cart(db:Session,user:User)->bool:
    lock_user(db,user)
    cart=get_active_cart(db,user)

    if cart:
        db.delete(cart)

    db.commit()
    return cart is not None
