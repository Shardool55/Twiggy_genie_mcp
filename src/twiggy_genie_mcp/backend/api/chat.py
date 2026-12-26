import json
import logging

from fastapi import APIRouter,Depends
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel,Field

from ..agent import genie
from ..core.security import bearer_scheme,get_current_user
from ..db.session import SessionLocal
from ..models.user import User

logger=logging.getLogger(__name__)

router=APIRouter(prefix="/chat",tags=["Genie"])

class ChatRequest(BaseModel):
    message:str=Field(min_length=1,max_length=1000)

def chat_user(credentials:HTTPAuthorizationCredentials=Depends(bearer_scheme))->User:
    #closes its session at once: a reply can take a minute, and a waiting stream should not hold a connection
    with SessionLocal() as db:
        return get_current_user(credentials,db)

@router.post("")
def send_message(
    data:ChatRequest,
    credentials:HTTPAuthorizationCredentials=Depends(bearer_scheme),
    user:User=Depends(chat_user),
):
    """Streams server-sent events: tool_call, tool_result, message, done, error."""
    async def stream():
        try:
            async for event,payload in genie.run_turn(user,credentials.credentials,data.message):
                yield f"event: {event}\ndata: {json.dumps(payload)}\n\n"
        except Exception:
            #the response has already started, so the error has to be an event too
            logger.exception("chat turn failed")
            yield 'event: error\ndata: {"text":"Something went wrong. Please try again."}\n\n'

    return StreamingResponse(stream(),media_type="text/event-stream")

@router.get("")
def get_history(user:User=Depends(chat_user)):
    messages,pending=genie.load_chat(user.id)
    return {
        "messages":[
            {"role":message["role"],"text":message["content"].partition("\n\n[App:")[0]}
            for message in messages
            if message["role"]=="user" or (message["role"]=="assistant" and "tool_calls" not in message)
        ],
        "awaiting_yes":pending is not None,
    }

@router.delete("")
def clear_history(user:User=Depends(chat_user)):
    genie.save_chat(user.id,[],None)
    return {"message":"Chat cleared"}
