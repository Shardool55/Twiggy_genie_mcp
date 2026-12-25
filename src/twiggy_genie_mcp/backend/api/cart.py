from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..models.user import User
from ..models.cart import Cart
from ..core.security import get_current_user
from ..services import cart as cart_service
from ..schemas.cart import (
    AddCartItem,UpdateCartItem,CartResponse,CartItemResponse
)


router=APIRouter(
    prefix="/cart",
    tags=["Cart"]
)

def build_cart_response(cart:Cart):
    return CartResponse(
        id=cart.id,
        restaurant_id=cart.restaurant_id,
        items=[
            CartItemResponse(
                id=item.id,
                dish_id=item.dish_id,
                quantity=item.quantity,
                unit_price=str(item.unit_price),
                dish_name=item.dish.name,
            )
            for item in cart.items
        ],
        total=cart_service.cart_total(cart),
    )

@router.get("",response_model=CartResponse)
def view_cart(
    db:Session=Depends(get_db),
    user:User=Depends(get_current_user),
):
    return build_cart_response(cart_service.view_cart(db,user))

@router.post("/items",response_model=CartResponse)
def add_item(
    data:AddCartItem,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    cart=cart_service.add_item(
        db,user,data.dish_id,data.quantity,
        replace_cart=data.replace_cart,
        exclude_allergens=data.exclude_allergens,
    )
    return build_cart_response(cart)

@router.patch("/items/{item_id}",response_model=CartResponse)
def update_item(
    item_id:str,
    data:UpdateCartItem,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    return build_cart_response(
        cart_service.update_item(db,user,item_id,data.quantity)
    )

@router.delete("/items/{item_id}",response_model=CartResponse)
def remove_item(
    item_id:str,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    return build_cart_response(cart_service.remove_item(db,user,item_id))

@router.delete("")
def clear_cart(
    db: Session=Depends(get_db),
    user: User=Depends(get_current_user),
):
    if cart_service.clear_cart(db,user):
        return {"message":"Cart cleared successfully"}

    return {"message":"Cart is already empty"}
