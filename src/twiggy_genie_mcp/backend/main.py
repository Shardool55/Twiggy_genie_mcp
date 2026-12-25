from fastapi import FastAPI,Request
from fastapi.responses import JSONResponse
from .core.config import settings
from .api.health import router as health_router
from .api.restaurants import router as restarant_router
from .api.auth import router as auth_router
from .api.cart import router as cart_router
from .api.eval import router as eval_router
from .api.orders import router as order_router
from .services.errors import ServiceError

app=FastAPI(
    title=settings.app_name,
    debug=settings.debug
)

app.include_router(
    health_router,
    prefix="/api"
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

@app.get('/')
def root():
    return {'message':'Welcome to Twiggy Genie'}