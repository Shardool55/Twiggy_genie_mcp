from fastapi import APIRouter,Depends,HTTPException,status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..models.user import User
from ..schemas.auth import (
    UserRegister,UserResponse,ProfileUpdate,LoginRequest,TokenResponse
)
from ..core.security import(
    verify_password,create_access_token,get_current_user
)

from ..services import users as user_service

router=APIRouter(prefix="/auth",tags=["Authentication"])

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data:UserRegister,
    db:Session=Depends(get_db),
):
    return user_service.create_user(db,**user_data.model_dump())

@router.post("/login",response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    db: Session= Depends(get_db),
):
    user=db.scalar(
        select(User).where(User.email==credentials.email.lower())
    )

    if not user or not verify_password(
        credentials.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token=create_access_token(user.id)

    return {
        "access_token":token,
        "token_type": "bearer",
    }

@router.get("/me",response_model=UserResponse)
def get_me(
    current_user: User=Depends(get_current_user),
):
    return current_user

@router.patch("/me",response_model=UserResponse)
def update_me(
    data:ProfileUpdate,
    db:Session=Depends(get_db),
    current_user: User=Depends(get_current_user),
):
    return user_service.update_profile(
        db,current_user,data.model_dump(exclude_none=True)
    )
