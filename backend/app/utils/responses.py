"""
Response Formatting Utilities
Standardized API response formats
"""

from typing import Any, Optional, Dict, List
from datetime import datetime


def success_response(
    data: Any = None,
    message: str = "Success",
    meta: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Format successful API response
    
    Args:
        data: Response data
        message: Success message
        meta: Additional metadata (pagination, etc.)
        
    Returns:
        Formatted response dictionary
    """
    response = {
        "success": True,
        "message": message,
        "data": data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    if meta:
        response["meta"] = meta
    
    return response


def error_response(
    message: str = "An error occurred",
    error_code: Optional[str] = None,
    details: Optional[Any] = None,
    status_code: int = 400
) -> Dict[str, Any]:
    """
    Format error API response
    
    Args:
        message: Error message
        error_code: Optional error code
        details: Additional error details
        status_code: HTTP status code
        
    Returns:
        Formatted error response dictionary
    """
    response = {
        "success": False,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    if error_code:
        response["error_code"] = error_code
    
    if details:
        response["details"] = details
    
    return response


def paginated_response(
    data: List[Any],
    total: int,
    page: int,
    page_size: int,
    message: str = "Success"
) -> Dict[str, Any]:
    """
    Format paginated API response
    
    Args:
        data: List of data items
        total: Total number of items
        page: Current page number
        page_size: Items per page
        message: Success message
        
    Returns:
        Formatted paginated response
    """
    total_pages = (total + page_size - 1) // page_size
    
    return success_response(
        data=data,
        message=message,
        meta={
            "pagination": {
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_previous": page > 1
            }
        }
    )


def validation_error_response(errors: Dict[str, List[str]]) -> Dict[str, Any]:
    """
    Format validation error response
    
    Args:
        errors: Dictionary of field errors
        
    Returns:
        Formatted validation error response
    """
    return error_response(
        message="Validation failed",
        error_code="VALIDATION_ERROR",
        details=errors,
        status_code=422
    )


def not_found_response(resource: str = "Resource") -> Dict[str, Any]:
    """
    Format not found error response
    
    Args:
        resource: Name of the resource not found
        
    Returns:
        Formatted not found response
    """
    return error_response(
        message=f"{resource} not found",
        error_code="NOT_FOUND",
        status_code=404
    )


def unauthorized_response(message: str = "Unauthorized access") -> Dict[str, Any]:
    """
    Format unauthorized error response
    
    Args:
        message: Unauthorized message
        
    Returns:
        Formatted unauthorized response
    """
    return error_response(
        message=message,
        error_code="UNAUTHORIZED",
        status_code=401
    )


def forbidden_response(message: str = "Forbidden access") -> Dict[str, Any]:
    """
    Format forbidden error response
    
    Args:
        message: Forbidden message
        
    Returns:
        Formatted forbidden response
    """
    return error_response(
        message=message,
        error_code="FORBIDDEN",
        status_code=403
    )
