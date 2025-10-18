"""
Interview Schemas - Simplified for External AI Interview System
Only handles scheduling and redirection to external AI interview application
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

from app.models.interview import InterviewStatus


class InterviewCreate(BaseModel):
    """Schema for creating/scheduling interview"""
    application_id: str = Field(..., description="Application ID")
    candidate_id: str = Field(..., description="Candidate ID")
    job_id: str = Field(..., description="Job ID")
    scheduled_date: datetime = Field(..., description="Interview date and time")
    scheduled_duration: int = Field(default=60, ge=15, le=480, description="Interview duration (15-480 min)")
    external_interview_url: str = Field(..., description="URL to external AI interview system")
    internal_notes: Optional[str] = Field(None, max_length=1000, description="Internal notes (not visible to candidate)")


class InterviewUpdate(BaseModel):
    """Schema for updating interview"""
    scheduled_date: Optional[datetime] = None
    scheduled_duration: Optional[int] = Field(None, ge=15, le=480)
    status: Optional[InterviewStatus] = None
    external_interview_id: Optional[str] = Field(None, description="ID from external AI interview system")
    cancellation_reason: Optional[str] = Field(None, max_length=500)
    internal_notes: Optional[str] = Field(None, max_length=1000)


class InterviewStatusUpdate(BaseModel):
    """Schema for external system to update interview status"""
    status: InterviewStatus = Field(..., description="Updated interview status")
    external_interview_id: Optional[str] = Field(None, description="ID in external AI system")


class InterviewResponse(BaseModel):
    """Schema for interview response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Interview ID")
    application_id: str
    job_id: str
    job_title: str
    candidate_id: str
    candidate_name: str
    candidate_email: str
    
    scheduled_date: datetime
    scheduled_duration: int
    
    external_interview_url: str
    external_interview_id: Optional[str] = None
    
    status: InterviewStatus
    
    internal_notes: Optional[str] = None
    cancellation_reason: Optional[str] = None
    
    created_at: datetime
    updated_at: datetime


class InterviewListItem(BaseModel):
    """Schema for interview list item"""
    id: str
    application_id: str
    candidate_id: str
    candidate_name: str
    job_title: str
    status: InterviewStatus
    scheduled_date: datetime
    external_interview_url: str


class InterviewListResponse(BaseModel):
    """Schema for paginated interview list response"""
    interviews: list[InterviewListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class InterviewRescheduleRequest(BaseModel):
    """Schema for rescheduling interview"""
    new_scheduled_date: datetime = Field(..., description="New interview date and time")
    reason: str = Field(..., min_length=1, max_length=500, description="Reason for rescheduling")
    notify_candidate: bool = Field(default=True, description="Send notification to candidate")


class InterviewCancelRequest(BaseModel):
    """Schema for cancelling interview"""
    reason: str = Field(..., min_length=1, max_length=500, description="Cancellation reason")
    notify_candidate: bool = Field(default=True, description="Send notification to candidate")


class InterviewAttendRequest(BaseModel):
    """Schema for candidate requesting to attend interview"""
    interview_id: str = Field(..., description="Interview ID")


class InterviewAttendResponse(BaseModel):
    """Response with redirect URL for candidate to attend interview"""
    interview_id: str
    redirect_url: str = Field(..., description="URL to redirect candidate to external AI interview")
    candidate_name: str
    job_title: str
    scheduled_date: datetime
    scheduled_duration: int
    message: str = Field(default="Click the link to start your AI interview")


class InterviewStatistics(BaseModel):
    """Interview statistics"""
    total_interviews: int = Field(default=0)
    scheduled: int = Field(default=0)
    completed: int = Field(default=0)
    cancelled: int = Field(default=0)
    no_show: int = Field(default=0)
    upcoming_interviews: int = Field(default=0)
