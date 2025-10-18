"""
Global Error Handler Middleware
Catches and formats all exceptions consistently
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from loguru import logger
from typing import Union
import traceback

from ..utils.responses import error_response
from ..utils.exceptions import (
    NotFoundException,
    UnauthorizedException,
    ForbiddenException,
    BadRequestException,
    ConflictException,
    ValidationException,
    InternalServerException
)
from ..config.settings import settings


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler for all unhandled exceptions
    
    Args:
        request: FastAPI request object
        exc: Exception that was raised
        
    Returns:
        JSONResponse with formatted error
    """
    # Log the exception with full traceback
    logger.error(f"Exception occurred: {type(exc).__name__}: {str(exc)}")
    logger.error(f"Request: {request.method} {request.url}")
    
    if settings.DEBUG:
        logger.error(f"Traceback: {traceback.format_exc()}")
    
    # Handle custom HTTP exceptions
    if isinstance(exc, (
        NotFoundException,
        UnauthorizedException,
        ForbiddenException,
        BadRequestException,
        ConflictException,
        ValidationException,
        InternalServerException
    )):
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response(
                message=exc.detail,
                error_code=type(exc).__name__.replace("Exception", "").upper(),
                status_code=exc.status_code
            )
        )
    
    # Handle Starlette HTTP exceptions
    if isinstance(exc, StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response(
                message=exc.detail,
                error_code="HTTP_ERROR",
                status_code=exc.status_code
            )
        )
    
    # Handle validation errors
    if isinstance(exc, RequestValidationError):
        errors = []
        for error in exc.errors():
            errors.append({
                "field": " -> ".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            })
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=error_response(
                message="Validation error",
                error_code="VALIDATION_ERROR",
                details=errors,
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        )
    
    # Handle database errors
    if "pymongo" in str(type(exc).__module__) or "motor" in str(type(exc).__module__):
        logger.error(f"Database error: {str(exc)}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_response(
                message="Database operation failed",
                error_code="DATABASE_ERROR",
                details=str(exc) if settings.DEBUG else None,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        )
    
    # Handle authentication errors
    if "jwt" in str(type(exc).__module__).lower() or "token" in str(exc).lower():
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content=error_response(
                message="Authentication failed",
                error_code="AUTH_ERROR",
                details=str(exc) if settings.DEBUG else None,
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        )
    
    # Handle file-related errors
    if isinstance(exc, (FileNotFoundError, IOError, OSError)):
        logger.error(f"File system error: {str(exc)}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_response(
                message="File operation failed",
                error_code="FILE_ERROR",
                details=str(exc) if settings.DEBUG else None,
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        )
    
    # Handle value errors
    if isinstance(exc, ValueError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=error_response(
                message="Invalid value provided",
                error_code="VALUE_ERROR",
                details=str(exc) if settings.DEBUG else None,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        )
    
    # Handle type errors
    if isinstance(exc, TypeError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=error_response(
                message="Invalid data type",
                error_code="TYPE_ERROR",
                details=str(exc) if settings.DEBUG else None,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        )
    
    # Handle all other exceptions
    logger.error(f"Unhandled exception: {type(exc).__name__}: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response(
            message="An unexpected error occurred",
            error_code="INTERNAL_ERROR",
            details=str(exc) if settings.DEBUG else "Please contact support",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """
    Handler for HTTP exceptions
    
    Args:
        request: FastAPI request object
        exc: HTTP exception
        
    Returns:
        JSONResponse with formatted error
    """
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(
            message=exc.detail,
            error_code="HTTP_ERROR",
            status_code=exc.status_code
        )
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Handler for request validation errors
    
    Args:
        request: FastAPI request object
        exc: Validation error
        
    Returns:
        JSONResponse with formatted validation errors
    """
    errors = []
    for error in exc.errors():
        errors.append({
            "field": " -> ".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"Validation error on {request.method} {request.url}: {errors}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response(
            message="Request validation failed",
            error_code="VALIDATION_ERROR",
            details=errors,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
        )
    )
