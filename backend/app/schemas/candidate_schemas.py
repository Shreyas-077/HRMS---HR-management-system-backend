"""
Candidate model Pydantic schemas for request/response validation
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from decimal import Decimal

from app.models.candidate import CandidateSource, CandidateStatus


class CandidateBase(BaseModel):
    """Base candidate schema"""
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr = Field(...)
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{1,14}$")


class CandidateCreate(CandidateBase):
    """Schema for creating candidate profile"""
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    
    source: CandidateSource = Field(default=CandidateSource.WEBSITE)
    referred_by: Optional[str] = Field(None, max_length=100)
    
    total_experience_years: Optional[int] = Field(None, ge=0, description="Total years of experience")
    current_company: Optional[str] = Field(None, max_length=100)
    current_designation: Optional[str] = Field(None, max_length=100)
    current_ctc: Optional[Decimal] = Field(None, ge=0, description="Current CTC in INR")
    expected_ctc: Optional[Decimal] = Field(None, ge=0, description="Expected CTC in INR")
    notice_period_days: Optional[int] = Field(None, ge=0, description="Notice period in days")
    
    skills: Optional[List[str]] = Field(None, description="Technical and soft skills")
    certifications: Optional[List[str]] = Field(None, description="Professional certifications")
    languages: Optional[List[str]] = Field(None, description="Languages known")
    
    linkedin_url: Optional[str] = Field(None, max_length=200)
    portfolio_url: Optional[str] = Field(None, max_length=200)


class CandidateUpdate(BaseModel):
    """Schema for updating candidate profile"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, pattern=r"^\+?[1-9]\d{1,14}$")
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    
    status: Optional[CandidateStatus] = None
    
    total_experience_years: Optional[int] = Field(None, ge=0)
    current_company: Optional[str] = Field(None, max_length=100)
    current_designation: Optional[str] = Field(None, max_length=100)
    current_ctc: Optional[Decimal] = Field(None, ge=0)
    expected_ctc: Optional[Decimal] = Field(None, ge=0)
    notice_period_days: Optional[int] = Field(None, ge=0)
    
    skills: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    
    linkedin_url: Optional[str] = Field(None, max_length=200)
    portfolio_url: Optional[str] = Field(None, max_length=200)
    profile_picture: Optional[str] = None


class CandidateResponse(CandidateBase):
    """Schema for candidate response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Candidate ID")
    status: CandidateStatus
    
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    
    source: CandidateSource
    referred_by: Optional[str] = None
    
    total_experience_years: Optional[int] = None
    current_company: Optional[str] = None
    current_designation: Optional[str] = None
    current_ctc: Optional[Decimal] = None
    expected_ctc: Optional[Decimal] = None
    notice_period_days: Optional[int] = None
    
    skills: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    profile_picture: Optional[str] = None
    
    resume_ids: Optional[List[str]] = Field(None, description="Uploaded resume IDs")
    application_ids: Optional[List[str]] = Field(None, description="Job application IDs")
    documents: Optional[List[str]] = Field(None, description="Additional document IDs")
    
    # AI Screening Results
    ai_screening_completed: bool = Field(default=False)
    ai_screening_score: Optional[Decimal] = None
    ai_screening_summary: Optional[str] = None
    ai_screened_at: Optional[datetime] = None
    
    created_at: datetime
    updated_at: Optional[datetime] = None


class CandidateListResponse(BaseModel):
    """Schema for candidate list item"""
    id: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    status: CandidateStatus
    source: CandidateSource
    total_experience_years: Optional[int] = None
    current_company: Optional[str] = None
    ai_screening_score: Optional[Decimal] = None
    created_at: datetime


class CandidateFilter(BaseModel):
    """Schema for candidate filters"""
    status: Optional[CandidateStatus] = None
    source: Optional[CandidateSource] = None
    min_experience: Optional[int] = Field(None, ge=0)
    max_experience: Optional[int] = Field(None, ge=0)
    skills: Optional[List[str]] = Field(None, description="Filter by skills")
    min_ai_score: Optional[Decimal] = Field(None, ge=0, le=100)
    search_query: Optional[str] = Field(None, description="Search in name, email, skills")


class CandidateRegistrationRequest(CandidateCreate):
    """Schema for candidate self-registration"""
    password: str = Field(..., min_length=8, description="Account password")


class CandidateStatistics(BaseModel):
    """Candidate statistics"""
    total_candidates: int = Field(default=0)
    by_status: dict = Field(default_factory=dict)
    by_source: dict = Field(default_factory=dict)
    average_experience: Decimal = Field(default=Decimal("0.0"))
    average_ai_score: Decimal = Field(default=Decimal("0.0"))
