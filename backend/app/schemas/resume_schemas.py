"""
Resume model Pydantic schemas for request/response validation
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from decimal import Decimal


class ResumeBase(BaseModel):
    """Base resume schema"""
    candidate_id: str = Field(..., description="Candidate ID")


class ResumeUpload(BaseModel):
    """Schema for resume upload metadata"""
    candidate_id: str = Field(..., description="Candidate ID")
    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    file_url: str = Field(..., description="Storage URL")
    file_type: str = Field(..., description="MIME type")


class ResumeUpdate(BaseModel):
    """Schema for updating resume data"""
    # Parsed Data
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    skills: Optional[List[str]] = None
    total_experience_years: Optional[int] = Field(None, ge=0)
    education: Optional[List[Dict]] = None
    
    # AI Analysis Results
    ai_analysis_completed: Optional[bool] = None
    overall_score: Optional[Decimal] = Field(None, ge=0, le=100)
    education_score: Optional[Decimal] = Field(None, ge=0, le=100)
    experience_score: Optional[Decimal] = Field(None, ge=0, le=100)
    skills_score: Optional[Decimal] = Field(None, ge=0, le=100)
    language_score: Optional[Decimal] = Field(None, ge=0, le=100)
    
    domain: Optional[str] = None
    strengths: Optional[List[str]] = None
    weaknesses: Optional[List[str]] = None
    skill_gaps: Optional[List[str]] = None
    recommendations: Optional[List[str]] = None
    
    keyword_density: Optional[Dict[str, int]] = None
    keywords_matched: Optional[List[str]] = None
    keywords_missing: Optional[List[str]] = None


class ResumeResponse(ResumeBase):
    """Schema for resume response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Resume ID")
    
    # File Information
    filename: str
    file_size: int
    file_url: str
    file_type: str
    version: int = Field(default=1)
    
    # Parsed Data
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    skills: Optional[List[str]] = None
    total_experience_years: Optional[int] = None
    education: Optional[List[Dict]] = None
    
    # AI Analysis Results
    ai_analysis_completed: bool = Field(default=False)
    ai_analyzed_at: Optional[datetime] = None
    
    overall_score: Optional[Decimal] = None
    education_score: Optional[Decimal] = None
    experience_score: Optional[Decimal] = None
    skills_score: Optional[Decimal] = None
    language_score: Optional[Decimal] = None
    
    domain: Optional[str] = None
    strengths: Optional[List[str]] = None
    weaknesses: Optional[List[str]] = None
    skill_gaps: Optional[List[str]] = None
    recommendations: Optional[List[str]] = None
    
    keyword_density: Optional[Dict[str, int]] = None
    keywords_matched: Optional[List[str]] = None
    keywords_missing: Optional[List[str]] = None
    
    created_at: datetime
    updated_at: Optional[datetime] = None


class ResumeListResponse(BaseModel):
    """Schema for resume list item"""
    id: str
    candidate_id: str
    filename: str
    file_size: int
    version: int
    ai_analysis_completed: bool
    overall_score: Optional[Decimal] = None
    created_at: datetime


class ResumeAnalysisRequest(BaseModel):
    """Schema for requesting resume analysis"""
    resume_id: str = Field(..., description="Resume ID to analyze")
    job_id: Optional[str] = Field(None, description="Optional job ID for targeted analysis")
    force_reanalysis: bool = Field(default=False, description="Force re-analysis even if already done")


class ResumeAnalysisResponse(BaseModel):
    """Schema for resume analysis result"""
    resume_id: str
    candidate_id: str
    
    analysis_completed: bool
    analysis_timestamp: datetime
    
    overall_score: Decimal
    education_score: Decimal
    experience_score: Decimal
    skills_score: Decimal
    language_score: Decimal
    
    domain: str
    strengths: List[str]
    weaknesses: List[str]
    skill_gaps: List[str]
    recommendations: List[str]
    
    keyword_analysis: Dict[str, Any]
    match_percentage: Optional[Decimal] = Field(None, description="Job match percentage if job_id provided")


class BulkResumeAnalysis(BaseModel):
    """Schema for bulk resume analysis"""
    resume_ids: List[str] = Field(..., min_length=1, description="List of resume IDs to analyze")
    job_id: Optional[str] = Field(None, description="Optional job ID for targeted analysis")


class ResumeComparisonRequest(BaseModel):
    """Schema for comparing resumes"""
    resume_ids: List[str] = Field(..., min_length=2, max_length=10, description="Resume IDs to compare (2-10)")
    job_id: Optional[str] = Field(None, description="Optional job ID for context")


class ResumeComparisonResponse(BaseModel):
    """Schema for resume comparison result"""
    resumes: List[ResumeResponse]
    comparison_matrix: Dict[str, Any] = Field(..., description="Comparison metrics")
    recommendations: List[str] = Field(..., description="Hiring recommendations")
