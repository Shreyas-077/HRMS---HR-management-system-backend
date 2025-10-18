"""
Application Model
Job applications from candidates
"""

from beanie import Document
from pydantic import Field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class ApplicationStatus(str, Enum):
    """Application status enum"""
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    SHORTLISTED = "shortlisted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEWED = "interviewed"
    SELECTED = "selected"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    OFFER_EXTENDED = "offer_extended"
    OFFER_ACCEPTED = "offer_accepted"
    OFFER_DECLINED = "offer_declined"


class Application(Document):
    """Job application model"""
    
    # References
    job_id: str = Field(..., index=True)
    job_title: str
    job_code: str
    candidate_id: str = Field(..., index=True)
    candidate_name: str
    candidate_email: str
    resume_id: Optional[str] = None  # Reference to Resume
    
    # Application Details
    status: ApplicationStatus = ApplicationStatus.SUBMITTED
    application_date: datetime = Field(default_factory=datetime.utcnow)
    
    # Cover Letter
    cover_letter: Optional[str] = None
    cover_letter_url: Optional[str] = None
    
    # Additional Questions (if any)
    questionnaire_responses: Optional[List[dict]] = []
    
    # Screening
    screening_completed: bool = False
    screening_date: Optional[datetime] = None
    screening_score: Optional[float] = None
    screening_notes: Optional[str] = None
    screened_by_id: Optional[str] = None
    screened_by_name: Optional[str] = None
    
    # AI Screening Results
    ai_screening_completed: bool = False
    ai_screening_date: Optional[datetime] = None
    ai_screening_score: Optional[float] = None
    ai_match_percentage: Optional[float] = None
    ai_recommendation: Optional[str] = None  # "strong_yes", "yes", "maybe", "no"
    ai_analysis_summary: Optional[str] = None
    
    # Interview
    interview_scheduled: bool = False
    interview_ids: List[str] = []  # References to Interview documents
    
    # Decision
    final_decision: Optional[str] = None  # "selected", "rejected"
    decision_date: Optional[datetime] = None
    decision_by_id: Optional[str] = None
    decision_by_name: Optional[str] = None
    decision_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    
    # Offer Details
    offer_extended_date: Optional[datetime] = None
    offer_letter_url: Optional[str] = None
    offered_salary: Optional[float] = None
    offer_response_date: Optional[datetime] = None
    offer_notes: Optional[str] = None
    
    # Timeline Tracking
    status_history: List[dict] = []  # [{"status": "...", "date": "...", "by": "..."}]
    
    # Notes
    internal_notes: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "applications"
        indexes = [
            "job_id",
            "candidate_id",
            "status",
            "application_date",
            [("job_id", 1), ("status", 1)],
            [("candidate_id", 1), ("application_date", -1)]
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            datetime: lambda dt: dt.isoformat() if dt else None
        }
    
    def add_status_history(self, status: str, by_user: str):
        """Add status change to history"""
        self.status_history.append({
            "status": status,
            "date": datetime.utcnow().isoformat(),
            "by": by_user
        })
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "507f1f77bcf86cd799439011",
                "job_title": "Senior Software Engineer",
                "job_code": "JOB-2024-001",
                "candidate_id": "507f1f77bcf86cd799439012",
                "candidate_name": "Alice Johnson",
                "candidate_email": "alice@example.com",
                "status": "submitted",
                "ai_screening_score": 85.5
            }
        }
