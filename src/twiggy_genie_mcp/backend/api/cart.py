from decimal import Decimal

from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session,selectinload

from ..db.session import get_db
from ..models.user import User
from ..models.cart import Cart,CartItem
from ..models.dish import Dish
from ..models.restaurant import Restaurant
from ..core.security import get_current_user
from ..schemas.cart import (
    AddCartItem,UpdateCartItem,CartResponse,CartItemResponse
)


router=APIRouter(
    prefix="/cart",
    tags=["Cart"]
)

def get_active_cart(db:Session,user_id:str):
    return db.scalar(
        select(Cart)
        .options(
            selectinload(Cart.items).selectinload(CartItem.dish)
        )
        .where(
            Cart.user_id==user_id,
            Cart.status=="active"
        )
    )

def build_cart_response(cart:Cart):
    items=[]
    total=Decimal("0.0")

    for item in cart.items:
        price=Decimal(str(item.unit_price))
        total+=price * item.quantity

        items.append(
            CartItemResponse(
                id=item.id,
                dish_id=item.dish_id,
                quantity=item.quantity,
                unit_price=price,
                dish_name=item.dish.name,
            )
        )

    return CartResponse(
        id=cart.id,
        restaurant_id=cart.restaurant_id,
        items=items,
        total=total
    )

@router.get("", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart = get_active_cart(db, user.id)

    if not cart:
        raise HTTPException(404, "Your cart is empty")

    return build_cart_response(cart)

@router.post("/items",response_model=CartResponse)
def add_item(
    data:AddCartItem,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    dish=db.scalar(
        select(Dish).where(Dish.id==data.dish_id)
    )

    if not dish:
        raise HTTPException(404,"Dish not found")

    restaurant=db.get(Restaurant,dish.restaurant_id)

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400,"Restaurant is closed")

    #Dietary restriction

    if user.diet=="veg" and dish.veg_type!="veg":
        raise HTTPException(400,"This dish violates your vegetarian preference")

    if user.diet=="jain" and not dish.jain_friendly:
        raise HTTPException(400,"This dish is not Jain-friendly")

    #Allergen restriction

    user_allergens={
        allergen.strip().casefold()
        for allergen in (user.allergens or [])
    }

    dish_allergens={
        allergen.strip().casefold()
        for allergen in (dish.allergens or [])
    }

    conflicts=user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            404,f"Dish contains your restricted allergen(s):{','.join(sorted(conflicts))}",
        )
    
    cart=get_active_cart(db,user.id)

    if cart and cart.restaurant_id!=restaurant.id:
        raise HTTPException(
            409,"Your cart contains items from another restaurant.Clear it first.",
        )

    if not cart:
        cart=Cart(
            user_id=user.id,
            restaurant_id=restaurant.id,
            status="active"
        )
        db.add(cart)
        db.flush()

    existing_item=next(
        (item for item in cart.items if item.dish_id==dish.id),
        None,
    )

    if existing_item:
        existing_item.quantity+=data.quantity
        if existing_item.quantity>20:
            raise HTTPException(400,"Maximum quantity per dish is 20")

    else:
        cart.items.append(
            CartItem(
                dish_id=dish.id,
                quantity=data.quantity,
                unit_price=float(dish.price)
            )
        )

    db.commit()

    cart = get_active_cart(db, user.id)
    return build_cart_response(cart)

@router.patch("/items/{item_id}",response_model=CartResponse)
def update_item(
    item_id:str,
    data:UpdateCartItem,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    cart=get_active_cart(db,user.id)

    if not cart:
        raise HTTPException(404,"Your cart is empty")

    item=next(
        (item for item in cart.items if item.id==item_id),
        None,
    )

    if not item:
        raise HTTPException(404,"Cart item not found")

    item.quantity=data.quantity
    db.commit()

    cart=get_active_cart(db,user.id)
    return build_cart_response(cart)

@router.delete("/item/{item_id}",response_model=CartResponse)
def remove_item(
    item_id:str,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    cart=get_active_cart(db,user.id)

    if not cart:
        raise HTTPException(404,"Your cart is empty")

    item=next(
        (item for item in cart.items if item.id==item_id),
        None,
    )

    if not item:
        raise HTTPException(404,"Cart item not found")

    db.delete(item)
    db.commit()

    cart=get_active_cart(db,user.id)

    if not cart or not cart.items:
        if cart:
            db.delete(cart)
            db.commit()
        raise HTTPException(200,"Item removed,cart is now empty")

    return build_cart_response(cart)

@router.delete("")
def clear_cart(
    db: Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    cart=get_active_cart(db,user.id)

    if not cart:
        return{"message":"Cart is already empty"}

    db.delete(cart)
    db.commit()

    return {"message":"Cart cleared successfully"}