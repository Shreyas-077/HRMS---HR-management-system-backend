"""
Candidate Model
Job candidate information
"""

from beanie import Document
from pydantic import EmailStr, Field
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


class CandidateSource(str, Enum):
    """Candidate source enum"""
    WEBSITE = "website"
    REFERRAL = "referral"
    LINKEDIN = "linkedin"
    JOB_PORTAL = "job_portal"
    RECRUITMENT_AGENCY = "recruitment_agency"
    CAMPUS = "campus"
    WALK_IN = "walk_in"
    OTHER = "other"


class CandidateStatus(str, Enum):
    """Candidate status enum"""
    NEW = "new"
    SCREENING = "screening"
    SHORTLISTED = "shortlisted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEWED = "interviewed"
    SELECTED = "selected"
    REJECTED = "rejected"
    OFFER_EXTENDED = "offer_extended"
    OFFER_ACCEPTED = "offer_accepted"
    OFFER_DECLINED = "offer_declined"
    JOINED = "joined"


class Candidate(Document):
    """Candidate model"""
    
    # Personal Information
    user_id: Optional[str] = None  # Reference to User if registered
    first_name: str
    last_name: str
    email: EmailStr = Field(..., unique=True, index=True)
    phone: str
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    
    # Address
    current_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    
    # Professional Information
    current_company: Optional[str] = None
    current_designation: Optional[str] = None
    total_experience: float = 0.0  # in years
    current_ctc: Optional[float] = None  # Current Cost to Company
    expected_ctc: Optional[float] = None  # Expected CTC
    notice_period: Optional[int] = None  # in days
    
    # Education
    highest_qualification: Optional[str] = None
    university: Optional[str] = None
    graduation_year: Optional[int] = None
    
    # Skills
    skills: List[str] = []
    certifications: List[str] = []
    languages: List[str] = []
    
    # Documents
    resume_url: Optional[str] = None
    cover_letter_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    
    # Application Info
    source: CandidateSource = CandidateSource.WEBSITE
    status: CandidateStatus = CandidateStatus.NEW
    referred_by: Optional[str] = None  # Employee ID if referral
    
    # AI Screening Results (from AI service)
    ai_screening_score: Optional[float] = None
    ai_screening_summary: Optional[str] = None
    ai_screening_date: Optional[datetime] = None
    
    # Notes
    internal_notes: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "candidates"
        indexes = [
            "email",
            "status",
            "source",
            "user_id"
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            date: lambda v: datetime.combine(v, datetime.min.time()) if v else None
        }
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
    
    class Config:
        json_schema_extra = {
            "example": {
                "first_name": "Alice",
                "last_name": "Johnson",
                "email": "alice.johnson@example.com",
                "phone": "+1234567890",
                "current_company": "Tech Corp",
                "current_designation": "Senior Developer",
                "total_experience": 5.5,
                "skills": ["Python", "FastAPI", "React"],
                "source": "linkedin",
                "status": "new"
            }
        }
