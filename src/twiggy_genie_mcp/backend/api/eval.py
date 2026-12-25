from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..schemas.auth import EvalTokenRequest,EvalTokenResponse
from ..services import users as user_service

router=APIRouter(prefix="/eval",tags=["Eval"])

#no login needed: the organisers' automated tests call this first
@router.post("/token",response_model=EvalTokenResponse)
def create_eval_token(
    profile:EvalTokenRequest,
    db:Session=Depends(get_db),
):
    return {"token":user_service.create_eval_token(db,**profile.model_dump())}
