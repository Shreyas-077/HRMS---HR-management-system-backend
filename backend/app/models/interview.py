"""
Interview Model
Interview scheduling (simplified - actual interviews conducted in external AI system)
"""

from beanie import Document
from pydantic import Field
from datetime import datetime
from typing import Optional
from enum import Enum


class InterviewStatus(str, Enum):
    """Interview status enum"""
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class Interview(Document):
    """
    Interview model - Simplified for external AI interview system
    This model only handles scheduling and stores reference to external AI interview
    """
    
    # References
    application_id: str = Field(..., index=True)
    job_id: str
    job_title: str
    candidate_id: str = Field(..., index=True)
    candidate_name: str
    candidate_email: str
    
    # Scheduling
    scheduled_date: datetime
    scheduled_duration: int = 60  # in minutes
    
    # External AI Interview System Integration
    external_interview_url: str  # URL where interview will be conducted
    external_interview_id: Optional[str] = None  # ID in external AI system
    
    # Status
    status: InterviewStatus = InterviewStatus.SCHEDULED
    
    # Notes
    internal_notes: Optional[str] = None
    cancellation_reason: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "interviews"
        indexes = [
            "application_id",
            "candidate_id",
            "job_id",
            "status",
            "scheduled_date",
            [("candidate_id", 1), ("scheduled_date", -1)]
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            datetime: lambda dt: dt.isoformat() if dt else None
        }
    
    class Config:
        json_schema_extra = {
            "example": {
                "application_id": "507f1f77bcf86cd799439011",
                "job_id": "507f1f77bcf86cd799439012",
                "job_title": "Senior Software Engineer",
                "candidate_id": "507f1f77bcf86cd799439013",
                "candidate_name": "Alice Johnson",
                "candidate_email": "alice@example.com",
                "scheduled_date": "2024-01-15T10:00:00",
                "scheduled_duration": 60,
                "external_interview_url": "https://ai-interview.example.com/interview/abc123",
                "status": "scheduled"
            }
        }
