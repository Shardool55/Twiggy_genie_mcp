from pathlib import Path

from fastapi import FastAPI,Request
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from .core.config import settings
from .api.restaurants import router as restarant_router
from .api.auth import router as auth_router
from .api.cart import router as cart_router
from .api.eval import router as eval_router
from .api.orders import router as order_router
from .api.chat import router as chat_router
from .services.errors import ServiceError
from .mcp_server import mcp,mcp_app

app=FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lambda app:mcp.session_manager.run()
)

app.include_router(
    restarant_router,
    prefix="/api"
)

app.include_router(
    auth_router,
    prefix="/api"
)

app.include_router(
    cart_router,
    prefix="/api"
)

app.include_router(
    order_router,
    prefix="/api"
)

app.include_router(
    eval_router,
    prefix="/api"
)

app.include_router(
    chat_router,
    prefix="/api"
)

@app.exception_handler(ServiceError)
def handle_service_error(request:Request,error:ServiceError):
    return JSONResponse(
        status_code=error.status,
        content={
            "detail":error.message,
            "code":error.code,
            "hint":error.hint,
        },
    )

STATIC=Path(__file__).parent/"static"

#fonts and photos for the chat page
app.mount("/static",StaticFiles(directory=STATIC))

#HEAD too, because uptime monitors use it
@app.api_route("/",methods=["GET","HEAD"],include_in_schema=False)
def chat_page():
    return FileResponse(STATIC/"index.html")

#keep this last: it catches every path the routes above did not match
app.mount("/",mcp_app)
