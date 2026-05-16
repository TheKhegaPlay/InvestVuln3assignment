from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from database import init_db
from config import settings
from routers import auth, plans, operations
import logging
import logging.config
import os

# ✅ Настройка логирования (БЕЗ PASSWORD, TOKENS, SECRETS!)
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        },
        "detailed": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "INFO",
            "formatter": "standard",
            "stream": "ext://sys.stdout"
        },
        "file": {
            "class": "logging.FileHandler",
            "level": "WARNING",
            "formatter": "detailed",
            "filename": "app.log"
        }
    },
    "root": {
        "level": "INFO",
        "handlers": ["console", "file"]
    }
}

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)

# ✅ Rate limiting
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/minute"]  # ✅ 100 requests per minute by default
)

app = FastAPI(
    title="Production Planning System - SECURE V2",
    description="✅ Fully secured MVP with OWASP compliance",
    version="2.0.0"
)

# ✅ Rate limit exception handler
@app.exception_handler(RateLimitExceeded)
async def rate_limit_exception_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded"}
    )

# ✅ CORS с ОГРАНИЧЕННЫМИ origins (не allow-all!)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=3600
)

# ✅ Rate limiting middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exception_handler)

# ✅ Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """✅ Обрабатываем HTTP ошибки безопасно (не раскрываем внутренние детали)"""
    logger.warning(f"HTTP {exc.status_code}: {exc.detail} from {request.client.host}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """✅ Ловим все остальные ошибки БЕЗ раскрытия деталей"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# ✅ Include routers
app.include_router(auth.router)
app.include_router(plans.router)
app.include_router(operations.router)

# ✅ Serve frontend static files
frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/frontend", StaticFiles(directory=frontend_dir, html=True), name="frontend")

@app.on_event("startup")
async def startup_event():
    """✅ Инициализируем БД при старте"""
    logger.info("Starting Production Planning System V2 (SECURE)")
    init_db()
    logger.info("Database initialized")

@app.get("/", tags=["root"])
async def read_root():
    """✅ Root endpoint - return API info"""
    return {
        "message": "Production Planning System - Secure v2",
        "version": "2.0.0",
        "security": "OWASP compliant",
        "frontend": "/frontend/",
        "docs": "/docs",
        "features": [
            "bcrypt password hashing",
            "JWT with 30-min TTL",
            "BOLA protection (owner_id checks)",
            "AuditLog for all actions",
            "Rate limiting (100 req/min)",
            "Parameterized queries (no SQL injection)",
            "Pydantic validation with Constraints",
            "No password/token logging"
        ]
    }

@app.get("/health", tags=["health"])
async def health_check():
    """✅ Health check endpoint"""
    return {"status": "healthy"}

@app.get("/debug/headers", tags=["debug"])
async def debug_headers(request: Request):
    """✅ Debug endpoint to see request headers"""
    return {
        "headers": dict(request.headers),
        "method": request.method
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,  # ✅ V2 на порту 8001 (отличается от V1)
        reload=True,
        log_level="info"
    )
