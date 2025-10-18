"""
FWC HRMS - FastAPI Backend
Main application entry point
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.config.settings import settings
from app.config.database import db
from app.utils.responses import error_response
from app.middleware.error_handler import (
    global_exception_handler as error_handler,
    http_exception_handler,
    validation_exception_handler
)

# Configure logger
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level=settings.LOG_LEVEL
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events
    """
    # Startup
    logger.info("🚀 Starting FWC HRMS Backend...")
    await db.connect_db()
    logger.info("✅ Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("🔌 Shutting down FWC HRMS Backend...")
    await db.close_db()
    logger.info("👋 Application shutdown complete")


# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="FastAPI backend for FWC HRMS with AI integration",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=["*"] if settings.CORS_ALLOW_METHODS == "*" else settings.CORS_ALLOW_METHODS.split(","),
    allow_headers=["*"] if settings.CORS_ALLOW_HEADERS == "*" else settings.CORS_ALLOW_HEADERS.split(","),
)


# Register Exception Handlers
app.add_exception_handler(Exception, error_handler)  # type: ignore
app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore
app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore


# Health Check Endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "debug": settings.DEBUG
    }


# Root Endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "docs": "/api/docs",
        "health": "/health"
    }


# Import and include routers
from app.routes import (
    auth_router,
    employee_router,
    attendance_router,
    payroll_router,
    performance_router,
    hr_router,
    manager_router,
    candidate_router,
    dashboard_router,
    upload_router,
    resume_screening_router
)

# Register all routers with /api prefix
app.include_router(auth_router, prefix="/api")
app.include_router(employee_router, prefix="/api")
app.include_router(attendance_router, prefix="/api")
app.include_router(payroll_router, prefix="/api")
app.include_router(performance_router, prefix="/api")
app.include_router(hr_router, prefix="/api")
app.include_router(manager_router, prefix="/api")
app.include_router(candidate_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(resume_screening_router, prefix="/api")

logger.info("✅ All API routes registered")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )

