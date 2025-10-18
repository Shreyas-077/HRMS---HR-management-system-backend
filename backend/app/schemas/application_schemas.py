"""
Application model Pydantic schemas for request/response validation
"""

from typing import Optional, List, Dict
from datetime import datetime, date
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal

from app.models.application import ApplicationStatus


class ApplicationBase(BaseModel):
    """Base application schema"""
    job_id: str = Field(..., description="Job ID")
    candidate_id: str = Field(..., description="Candidate ID")


class ApplicationCreate(ApplicationBase):
    """Schema for creating job application"""
    resume_id: str = Field(..., description="Resume ID to use for this application")
    cover_letter: Optional[str] = Field(None, max_length=5000, description="Cover letter text")
    additional_documents: Optional[List[str]] = Field(None, description="Additional document IDs")
    questionnaire_responses: Optional[Dict[str, str]] = Field(None, description="Application questionnaire answers")


class ApplicationUpdate(BaseModel):
    """Schema for updating application"""
    status: Optional[ApplicationStatus] = None
    cover_letter: Optional[str] = Field(None, max_length=5000)
    additional_documents: Optional[List[str]] = None
    
    # Manual Screening
    manual_screening_completed: Optional[bool] = None
    manual_screening_score: Optional[Decimal] = Field(None, ge=0, le=100)
    manual_screening_notes: Optional[str] = Field(None, max_length=2000)
    screened_by: Optional[str] = None
    
    # AI Screening
    ai_screening_completed: Optional[bool] = None
    ai_screening_score: Optional[Decimal] = Field(None, ge=0, le=100)
    ai_screening_summary: Optional[str] = Field(None, max_length=2000)
    ai_screening_recommendations: Optional[List[str]] = None
    
    # Final Decision
    final_decision: Optional[str] = Field(None, pattern="^(selected|rejected|on_hold|)$")
    rejection_reason: Optional[str] = Field(None, max_length=1000)
    
    # Offer Details
    offer_letter_sent: Optional[bool] = None
    offer_letter_url: Optional[str] = None
    offered_salary: Optional[Decimal] = Field(None, ge=0)
    offer_sent_date: Optional[date] = None
    offer_expiry_date: Optional[date] = None
    offer_accepted: Optional[bool] = None
    offer_accepted_date: Optional[date] = None


class ApplicationResponse(ApplicationBase):
    """Schema for application response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Application ID")
    status: ApplicationStatus
    
    resume_id: str
    cover_letter: Optional[str] = None
    additional_documents: Optional[List[str]] = None
    questionnaire_responses: Optional[Dict[str, str]] = None
    
    # Candidate & Job Details
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    job_title: Optional[str] = None
    
    # Manual Screening
    manual_screening_completed: bool = Field(default=False)
    manual_screening_score: Optional[Decimal] = None
    manual_screening_notes: Optional[str] = None
    screened_by: Optional[str] = None
    screened_by_name: Optional[str] = None
    screened_at: Optional[datetime] = None
    
    # AI Screening
    ai_screening_completed: bool = Field(default=False)
    ai_screening_score: Optional[Decimal] = None
    ai_screening_summary: Optional[str] = None
    ai_screening_recommendations: Optional[List[str]] = None
    ai_screened_at: Optional[datetime] = None
    
    # Interview Tracking
    interview_ids: Optional[List[str]] = Field(None, description="Associated interview IDs")
    total_interviews: int = Field(default=0)
    
    # Final Decision
    final_decision: Optional[str] = None
    rejection_reason: Optional[str] = None
    decided_by: Optional[str] = None
    decided_at: Optional[datetime] = None
    
    # Offer Details
    offer_letter_sent: bool = Field(default=False)
    offer_letter_url: Optional[str] = None
    offered_salary: Optional[Decimal] = None
    offer_sent_date: Optional[date] = None
    offer_expiry_date: Optional[date] = None
    offer_accepted: Optional[bool] = None
    offer_accepted_date: Optional[date] = None
    
    # Status History
    status_history: Optional[List[Dict]] = Field(None, description="Application status change history")
    
    applied_at: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None


class ApplicationListResponse(BaseModel):
    """Schema for application list item"""
    id: str
    job_id: str
    job_title: Optional[str] = None
    candidate_id: str
    candidate_name: Optional[str] = None
    status: ApplicationStatus
    manual_screening_score: Optional[Decimal] = None
    ai_screening_score: Optional[Decimal] = None
    total_interviews: int
    applied_at: datetime


class ApplicationFilter(BaseModel):
    """Schema for application filters"""
    job_id: Optional[str] = None
    candidate_id: Optional[str] = None
    status: Optional[ApplicationStatus] = None
    min_ai_score: Optional[Decimal] = Field(None, ge=0, le=100)
    min_manual_score: Optional[Decimal] = Field(None, ge=0, le=100)
    has_interviews: Optional[bool] = None
    applied_after: Optional[datetime] = None
    applied_before: Optional[datetime] = None


class ApplicationScreeningRequest(BaseModel):
    """Schema for manual screening"""
    screening_score: Decimal = Field(..., ge=0, le=100, description="Screening score (0-100)")
    screening_notes: Optional[str] = Field(None, max_length=2000, description="Screening notes")
    decision: Optional[str] = Field(None, pattern="^(shortlist|reject|hold)$")


class ApplicationShortlistRequest(BaseModel):
    """Schema for shortlisting application"""
    notes: Optional[str] = Field(None, max_length=1000)


class ApplicationRejectRequest(BaseModel):
    """Schema for rejecting application"""
    rejection_reason: str = Field(..., min_length=1, max_length=1000, description="Rejection reason")


class OfferLetterRequest(BaseModel):
    """Schema for sending offer letter"""
    offered_salary: Decimal = Field(..., gt=0, description="Offered salary")
    offer_expiry_date: date = Field(..., description="Offer expiry date")
    offer_letter_url: Optional[str] = Field(None, description="Generated offer letter URL")
    additional_notes: Optional[str] = Field(None, max_length=1000)


class OfferAcceptanceRequest(BaseModel):
    """Schema for candidate accepting offer"""
    accepted: bool = Field(..., description="Accept or decline offer")
    comments: Optional[str] = Field(None, max_length=500)


class ApplicationStatistics(BaseModel):
    """Application statistics"""
    total_applications: int = Field(default=0)
    by_status: Dict[str, int] = Field(default_factory=dict)
    average_ai_score: Decimal = Field(default=Decimal("0.0"))
    average_manual_score: Decimal = Field(default=Decimal("0.0"))
    pending_screening: int = Field(default=0)
    shortlisted: int = Field(default=0)
    offers_sent: int = Field(default=0)
    offers_accepted: int = Field(default=0)
