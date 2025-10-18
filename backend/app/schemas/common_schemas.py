"""
Common Pydantic schemas used across the application
"""

from typing import Optional, Any, Dict, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class PaginationParams(BaseModel):
    """Query parameters for pagination"""
    page: int = Field(default=1, ge=1, description="Page number (starts at 1)")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page (max 100)")
    
    @property
    def skip(self) -> int:
        """Calculate number of items to skip"""
        return (self.page - 1) * self.page_size


class PaginationMeta(BaseModel):
    """Pagination metadata"""
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_previous: bool = Field(..., description="Whether there is a previous page")


class PaginatedResponse(BaseModel):
    """Paginated response wrapper"""
    data: List[Any] = Field(..., description="List of items")
    meta: PaginationMeta = Field(..., description="Pagination metadata")
    message: str = Field(default="Success", description="Response message")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SuccessResponse(BaseModel):
    """Standard success response"""
    success: bool = Field(default=True)
    message: str = Field(default="Success")
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorDetail(BaseModel):
    """Error detail structure"""
    field: Optional[str] = Field(None, description="Field that caused the error")
    message: str = Field(..., description="Error message")
    code: Optional[str] = Field(None, description="Error code")


class ErrorResponse(BaseModel):
    """Standard error response"""
    success: bool = Field(default=False)
    message: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(None, description="Error code")
    details: Optional[List[ErrorDetail]] = Field(None, description="Detailed error information")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MessageResponse(BaseModel):
    """Simple message response"""
    message: str = Field(..., description="Response message")
    success: bool = Field(default=True)


class IDResponse(BaseModel):
    """Response containing an ID"""
    id: str = Field(..., description="Resource ID")
    message: str = Field(default="Success")


class BulkOperationResult(BaseModel):
    """Result of bulk operations"""
    total: int = Field(..., description="Total number of items processed")
    successful: int = Field(..., description="Number of successful operations")
    failed: int = Field(..., description="Number of failed operations")
    errors: Optional[List[Dict[str, Any]]] = Field(None, description="List of errors")


class DateRangeFilter(BaseModel):
    """Date range filter for queries"""
    start_date: Optional[datetime] = Field(None, description="Start date (inclusive)")
    end_date: Optional[datetime] = Field(None, description="End date (inclusive)")


class SearchParams(BaseModel):
    """Search parameters"""
    query: str = Field(..., min_length=1, description="Search query")
    fields: Optional[List[str]] = Field(None, description="Fields to search in")


class SortParams(BaseModel):
    """Sorting parameters"""
    sort_by: str = Field(..., description="Field to sort by")
    sort_order: str = Field(default="asc", pattern="^(asc|desc)$", description="Sort order: asc or desc")


class FileUploadResponse(BaseModel):
    """Response for file upload"""
    file_id: str = Field(..., description="Uploaded file ID")
    filename: str = Field(..., description="Original filename")
    file_url: str = Field(..., description="File access URL")
    file_size: int = Field(..., description="File size in bytes")
    content_type: str = Field(..., description="MIME type")
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Health status")
    app: str = Field(..., description="Application name")
    version: str = Field(..., description="Application version")
    debug: bool = Field(..., description="Debug mode status")
    database: Optional[str] = Field(None, description="Database connection status")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class StatisticsResponse(BaseModel):
    """Generic statistics response"""
    model_config = ConfigDict(extra='allow')
    
    total: int = Field(default=0, description="Total count")
    period: Optional[str] = Field(None, description="Time period")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
