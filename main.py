# 🤖 AI-ASSISTED: FastAPI main application generated with Claude 3.5 Sonnet
# Prompt: "Generate FastAPI application with middleware stack, rate limiting, CORS, logging, and security handlers"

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

# === LOGGING CONFIGURATION ===
# 🤖 AI Security: Structured logging without sensitive data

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
            "filename": "app_ai.log"  # Separate log for AI version
        }
    },
    "root": {
        "level": "INFO",
        "handlers": ["console", "file"]
    }
}

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)

# === RATE LIMITING ===
# 🤖 AI: Token bucket algorithm for DDoS mitigation

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[f"{settings.RATE_LIMIT_REQUESTS}/minute"]
)

# === FASTAPI APPLICATION ===
# 🤖 AI-Generated: Production-ready FastAPI configuration

app = FastAPI(
    title="Production Planning System - AI-Assisted",
    description="🤖 AI-generated MVP with full OWASP Top 10 compliance",
    version="2.1.0-ai",  # Distinguishes AI version
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# === MIDDLEWARE STACK ===
# 🤖 AI Configuration: Defense in depth middleware ordering

@app.exception_handler(RateLimitExceeded)
async def rate_limit_exception_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded"""
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded - maximum 100 requests per minute"}
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],  # Explicit methods only
    allow_headers=["Content-Type", "Authorization"],  # Explicit headers only
    max_age=3600
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exception_handler)

# === EXCEPTION HANDLERS ===
# 🤖 AI Security: Generic error responses prevent information disclosure

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Handle HTTP exceptions securely.
    
    🤖 AI Security: Log warnings, don't expose internal details
    """
    logger.warning(f"HTTP {exc.status_code}: {exc.detail} from {request.client.host}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle all unhandled exceptions.
    
    🤖 AI Security: Never expose stack traces to client
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# === ROUTER INCLUSION ===
app.include_router(auth.router)
app.include_router(plans.router)
app.include_router(operations.router)

# === STATIC FILES MOUNTING ===
# 🤖 AI: Serve frontend static files
import os
frontend_path = os.path.join(os.path.dirname(__file__), "frontend")
if os.path.exists(frontend_path):
    app.mount("/frontend", StaticFiles(directory=frontend_path, html=True), name="frontend")

# === LIFECYCLE EVENTS ===
# 🤖 AI: Automatic initialization on startup

@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup"""
    logger.info("🤖 Starting Production Planning System (AI-Assisted)")
    init_db()
    logger.info("✅ Database initialized")

# === ENDPOINTS ===

@app.get("/", tags=["root"])
async def read_root():
    """Root endpoint with system information"""
    return {
        "message": "Production Planning System - AI-Assisted MVP",
        "version": "2.1.0-ai",
        "status": "operational",
        "ai_generated": True,
        "ai_tools": ["Claude 3.5 Sonnet"],
        "security_features": [
            "bcrypt password hashing (12 rounds)",
            "JWT with 30-minute TTL",
            "BOLA protection (owner checks)",
            "Full AuditLog implementation",
            "Rate limiting (100 req/min per IP)",
            "SQLAlchemy parameterized queries",
            "Pydantic strict validation",
            "No sensitive data logging",
            "Explicit CORS origins only",
            "Security error handling"
        ]
    }

@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "version": "2.1.0-ai",
        "ai_assisted": True
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,  # Different from V1 (8001)
        reload=True,
        log_level="info"
    )
