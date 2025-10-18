"""
Job Model
Job postings and positions
"""

from beanie import Document
from pydantic import Field
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


class JobStatus(str, Enum):
    """Job status enum"""
    DRAFT = "draft"
    OPEN = "open"
    CLOSED = "closed"
    ON_HOLD = "on_hold"
    CANCELLED = "cancelled"


class JobType(str, Enum):
    """Job type enum"""
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    FREELANCE = "freelance"


class ExperienceLevel(str, Enum):
    """Experience level enum"""
    ENTRY_LEVEL = "entry_level"
    MID_LEVEL = "mid_level"
    SENIOR_LEVEL = "senior_level"
    LEAD = "lead"
    EXECUTIVE = "executive"


class Job(Document):
    """Job posting model"""
    
    # Basic Information
    job_title: str = Field(..., index=True)
    job_code: str = Field(..., unique=True)
    department: str
    location: str
    
    # Job Details
    job_type: JobType = JobType.FULL_TIME
    experience_level: ExperienceLevel
    min_experience: int = 0  # in years
    max_experience: Optional[int] = None  # in years
    
    # Description
    job_description: str
    responsibilities: List[str] = []
    requirements: List[str] = []
    required_skills: List[str] = []
    optional_skills: List[str] = []
    qualifications: List[str] = []
    
    # Compensation
    min_salary: Optional[float] = None
    max_salary: Optional[float] = None
    currency: str = "USD"
    benefits: List[str] = []
    
    # Status and Dates
    status: JobStatus = JobStatus.DRAFT
    posted_date: Optional[date] = None
    application_deadline: Optional[date] = None
    number_of_openings: int = 1
    
    # Posted By
    posted_by_id: str  # HR user ID
    posted_by_name: str
    hiring_manager_id: Optional[str] = None
    hiring_manager_name: Optional[str] = None
    
    # Application Stats
    total_applications: int = 0
    screened_applications: int = 0
    shortlisted_applications: int = 0
    rejected_applications: int = 0
    
    # AI Screening Config (for integration)
    ai_screening_enabled: bool = False
    ai_screening_threshold: Optional[float] = 0.7  # 70%
    required_keywords: List[str] = []
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "jobs"
        indexes = [
            "job_code",
            "job_title",
            "department",
            "status",
            "posted_date"
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            date: lambda v: datetime.combine(v, datetime.min.time()) if v else None
        }
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_title": "Senior Software Engineer",
                "job_code": "JOB-2024-001",
                "department": "Engineering",
                "location": "Remote",
                "job_type": "full_time",
                "experience_level": "senior_level",
                "min_experience": 5,
                "max_experience": 8,
                "job_description": "We are looking for...",
                "required_skills": ["Python", "FastAPI", "MongoDB"],
                "number_of_openings": 2,
                "status": "open"
            }
        }
