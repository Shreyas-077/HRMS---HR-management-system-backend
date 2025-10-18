"""
Job model Pydantic schemas for request/response validation
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal

from app.models.job import JobStatus, JobType, ExperienceLevel
from app.schemas.common_schemas import PaginationMeta


class JobBase(BaseModel):
    """Base job schema"""
    title: str = Field(..., min_length=1, max_length=200)
    department: str = Field(..., min_length=1, max_length=100)
    location: str = Field(..., min_length=1, max_length=200)
    job_type: JobType = Field(...)
    experience_level: ExperienceLevel = Field(...)


class JobCreate(JobBase):
    """Schema for creating job posting"""
    description: str = Field(..., min_length=10, description="Job description")
    requirements: List[str] = Field(..., min_length=1, description="Job requirements")
    responsibilities: List[str] = Field(..., min_length=1, description="Job responsibilities")
    
    required_skills: List[str] = Field(..., min_length=1, description="Required skills")
    preferred_skills: Optional[List[str]] = Field(None, description="Preferred skills")
    
    min_experience_years: int = Field(..., ge=0, description="Minimum years of experience")
    max_experience_years: Optional[int] = Field(None, ge=0, description="Maximum years of experience")
    
    min_salary: Optional[Decimal] = Field(None, ge=0, description="Minimum salary")
    max_salary: Optional[Decimal] = Field(None, ge=0, description="Maximum salary")
    
    number_of_positions: int = Field(default=1, ge=1, description="Number of openings")
    deadline: Optional[date] = Field(None, description="Application deadline")
    
    benefits: Optional[List[str]] = Field(None, description="Job benefits")
    
    # AI Screening Configuration
    ai_screening_enabled: bool = Field(default=False)
    ai_screening_threshold: Optional[Decimal] = Field(None, ge=0, le=100)
    ai_screening_keywords: Optional[List[str]] = None


class JobUpdate(BaseModel):
    """Schema for updating job posting"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    department: Optional[str] = Field(None, min_length=1, max_length=100)
    location: Optional[str] = Field(None, min_length=1, max_length=200)
    job_type: Optional[JobType] = None
    experience_level: Optional[ExperienceLevel] = None
    status: Optional[JobStatus] = None
    
    description: Optional[str] = Field(None, min_length=10)
    requirements: Optional[List[str]] = None
    responsibilities: Optional[List[str]] = None
    
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    
    min_experience_years: Optional[int] = Field(None, ge=0)
    max_experience_years: Optional[int] = Field(None, ge=0)
    
    min_salary: Optional[Decimal] = Field(None, ge=0)
    max_salary: Optional[Decimal] = Field(None, ge=0)
    
    number_of_positions: Optional[int] = Field(None, ge=1)
    deadline: Optional[date] = None
    
    benefits: Optional[List[str]] = None
    
    ai_screening_enabled: Optional[bool] = None
    ai_screening_threshold: Optional[Decimal] = Field(None, ge=0, le=100)
    ai_screening_keywords: Optional[List[str]] = None


class JobResponse(JobBase):
    """Schema for job response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Job ID")
    status: JobStatus
    
    description: str
    requirements: List[str]
    responsibilities: List[str]
    
    required_skills: List[str]
    preferred_skills: Optional[List[str]] = None
    
    min_experience_years: int
    max_experience_years: Optional[int] = None
    
    min_salary: Optional[Decimal] = None
    max_salary: Optional[Decimal] = None
    
    number_of_positions: int
    deadline: Optional[date] = None
    
    benefits: Optional[List[str]] = None
    
    # Application Statistics
    total_applications: int = Field(default=0)
    shortlisted_applications: int = Field(default=0)
    rejected_applications: int = Field(default=0)
    pending_applications: int = Field(default=0)
    
    # AI Screening
    ai_screening_enabled: bool
    ai_screening_threshold: Optional[Decimal] = None
    ai_screening_keywords: Optional[List[str]] = None
    
    posted_by: str
    posted_by_name: Optional[str] = None
    posted_at: datetime
    
    created_at: datetime
    updated_at: Optional[datetime] = None


class JobListItem(BaseModel):
    """Schema for job list item"""
    id: str
    title: str
    department: str
    location: str
    job_type: JobType
    experience_level: ExperienceLevel
    status: JobStatus
    number_of_positions: int
    total_applications: int
    deadline: Optional[date] = None
    posted_at: datetime


class JobListResponse(BaseModel):
    """Schema for paginated job list response"""
    jobs: List[JobListItem]
    pagination: PaginationMeta


class JobFilter(BaseModel):
    """Schema for job filters"""
    department: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[JobType] = None
    experience_level: Optional[ExperienceLevel] = None
    status: Optional[JobStatus] = None
    posted_by: Optional[str] = None
    search_query: Optional[str] = Field(None, description="Search in title, description")


class JobPublicResponse(BaseModel):
    """Schema for public job listing (for candidates)"""
    id: str
    title: str
    department: str
    location: str
    job_type: JobType
    experience_level: ExperienceLevel
    description: str
    requirements: List[str]
    responsibilities: List[str]
    required_skills: List[str]
    preferred_skills: Optional[List[str]] = None
    min_experience_years: int
    max_experience_years: Optional[int] = None
    benefits: Optional[List[str]] = None
    deadline: Optional[date] = None
    posted_at: datetime


class JobStatistics(BaseModel):
    """Job statistics"""
    total_jobs: int = Field(default=0)
    open_jobs: int = Field(default=0)
    closed_jobs: int = Field(default=0)
    total_applications: int = Field(default=0)
    by_department: dict = Field(default_factory=dict)
    by_job_type: dict = Field(default_factory=dict)
