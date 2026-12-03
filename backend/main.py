from contextlib import asynccontextmanager
import os
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from backend.core.config import settings
from backend.core.database import get_db_backend_info, init_db
from backend.core.limiter import limiter
from backend.routers.auth import router as auth_router
from backend.routers.chat import router as chat_router
from backend.routers.crop import router as crop_router
from backend.routers.disease import router as disease_router
from backend.routers.fertilizer import router as fertilizer_router
from backend.routers.market import router as market_router
from backend.routers.weather import router as weather_router
from backend.routers.yield_pred import router as yield_router


def _warmup_ml_models() -> None:
    try:
        from backend.services.disease_service import _load_disease_assets

        _load_disease_assets()
    except Exception:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database schema and warm up ML models on startup."""
    init_db()
    if os.getenv("KISANMITRA_TESTING") != "1":
        threading.Thread(target=_warmup_ml_models, daemon=True).start()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="AI-powered agriculture decision platform for farmers.",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(crop_router)
app.include_router(fertilizer_router)
app.include_router(yield_router)
app.include_router(disease_router)
app.include_router(weather_router)
app.include_router(market_router)
app.include_router(chat_router)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Health check reporting service status and active DB dialect."""
    db_info = get_db_backend_info()
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "db_dialect": db_info["dialect"],
    }
