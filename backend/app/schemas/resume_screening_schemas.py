"""
Resume Screening Schemas
Pydantic schemas for resume screening API
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


# ==================== Job Screening Config Schemas ====================

class JobScreeningConfigCreate(BaseModel):
    """Schema for creating job screening config"""
    job_title: str = Field(..., min_length=1, max_length=200)
    job_description: str = Field(..., min_length=10)
    job_id: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    optional_skills: List[str] = Field(default_factory=list)
    custom_keywords: List[str] = Field(default_factory=list)
    required_education_level: int = Field(default=3, ge=1, le=5)
    required_experience_years: float = Field(default=0, ge=0)
    target_domain: str = Field(default="IT")
    use_gemini_ai: bool = Field(default=False)
    gemini_api_key: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_title": "Senior Software Engineer",
                "job_description": "We are seeking a highly skilled Senior Software Engineer...",
                "required_skills": ["Python", "JavaScript", "React"],
                "optional_skills": ["Docker", "Kubernetes"],
                "custom_keywords": ["agile", "scrum"],
                "required_education_level": 3,
                "required_experience_years": 5,
                "target_domain": "IT",
                "use_gemini_ai": True
            }
        }


class JobScreeningConfigUpdate(BaseModel):
    """Schema for updating job screening config"""
    job_title: Optional[str] = None
    job_description: Optional[str] = None
    required_skills: Optional[List[str]] = None
    optional_skills: Optional[List[str]] = None
    custom_keywords: Optional[List[str]] = None
    required_education_level: Optional[int] = Field(None, ge=1, le=5)
    required_experience_years: Optional[float] = Field(None, ge=0)
    target_domain: Optional[str] = None
    use_gemini_ai: Optional[bool] = None
    is_active: Optional[bool] = None


class JobScreeningConfigResponse(BaseModel):
    """Schema for job screening config response"""
    id: str
    job_title: str
    job_description: str
    job_id: Optional[str] = None
    required_skills: List[str]
    optional_skills: List[str]
    custom_keywords: List[str]
    required_education_level: int
    required_experience_years: float
    target_domain: str
    use_gemini_ai: bool
    scoring_weights: Optional[Dict[str, float]] = None
    created_by: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Resume Analysis Schemas ====================

class AnalyzeSingleResumeRequest(BaseModel):
    """Schema for single resume analysis request"""
    resume_id: str = Field(..., description="Resume database ID")
    job_config_id: str = Field(..., description="Job screening config ID")
    custom_skills: Optional[List[str]] = Field(None, description="Custom skills to look for")
    
    class Config:
        json_schema_extra = {
            "example": {
                "resume_id": "507f1f77bcf86cd799439011",
                "job_config_id": "507f1f77bcf86cd799439012",
                "custom_skills": ["FastAPI", "MongoDB"]
            }
        }


class AnalyzeBulkResumesRequest(BaseModel):
    """Schema for bulk resume analysis request"""
    resume_folder: str = Field(..., description="Path to folder containing resumes")
    job_config_id: str = Field(..., description="Job screening config ID")
    custom_skills: Optional[List[str]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "resume_folder": "/uploads/temp_resumes/batch_001",
                "job_config_id": "507f1f77bcf86cd799439012",
                "custom_skills": []
            }
        }


# ==================== Screening Result Schemas ====================

class CandidateInfoSchema(BaseModel):
    """Basic candidate information"""
    name: str
    email: str


class ScoreBreakdownSchema(BaseModel):
    """Score breakdown"""
    overall_score: float
    composite_score: float
    education_score: float
    experience_score: float
    skills_score: float
    domain_score: float
    language_score: float
    keyword_coverage: float


class SkillAnalysisSchema(BaseModel):
    """Skill analysis details"""
    matched_required_skills: List[str]
    matched_optional_skills: List[str]
    missing_required_skills: List[str]
    matched_keywords: List[str]
    missing_keywords: List[str]


class AIInsightsSchema(BaseModel):
    """AI-generated insights"""
    recommendation: Optional[str] = None
    match_score: Optional[float] = None
    strengths: List[str] = []
    weaknesses: List[str] = []
    red_flags: List[str] = []
    standout_features: List[str] = []


class ResumeScreeningResultResponse(BaseModel):
    """Schema for screening result response"""
    id: str
    resume_id: str
    candidate_id: str
    job_config_id: Optional[str] = None
    
    # Candidate info
    candidate_name: str
    candidate_email: str
    file_name: str
    
    # Scores
    overall_score: float
    composite_score: float
    education_score: float
    experience_score: float
    skills_score: float
    domain_score: float
    language_score: float
    keyword_coverage: float
    
    # Analysis
    recommendation: str
    ranking: Optional[int] = None
    
    # Extracted data
    extracted_skills: List[str]
    total_experience_years: float
    education_level: str
    primary_domain: str
    
    # Skill matching
    matched_required_skills: List[str]
    matched_optional_skills: List[str]
    missing_required_skills: List[str]
    
    # AI insights (if available)
    ai_recommendation: Optional[str] = None
    ai_match_score: Optional[float] = None
    ai_strengths: List[str] = []
    ai_weaknesses: List[str] = []
    
    # Context
    screening_type: str
    job_title: str
    
    # Timestamps
    screened_at: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True


class ResumeScreeningResultDetailResponse(BaseModel):
    """Detailed screening result with full analysis"""
    id: str
    resume_id: str
    candidate_id: str
    job_config_id: Optional[str] = None
    
    # Candidate info
    candidate_name: str
    candidate_email: str
    file_name: str
    file_path: str
    
    # All scores
    overall_score: float
    composite_score: float
    education_score: float
    experience_score: float
    skills_score: float
    domain_score: float
    language_score: float
    keyword_coverage: float
    
    # Full parsed data
    extracted_skills: List[str]
    skill_categories: Dict[str, List[str]]
    total_experience_years: float
    education_level: str
    primary_domain: str
    domain_confidence: float
    experience_details: List[Dict[str, Any]]
    education_details: List[Dict[str, Any]]
    
    # Skill analysis
    matched_required_skills: List[str]
    matched_optional_skills: List[str]
    missing_required_skills: List[str]
    matched_keywords: List[str]
    missing_keywords: List[str]
    recommendation: str
    ranking: Optional[int] = None
    
    # Detailed scores
    detailed_scores: Dict[str, Any]
    
    # AI analysis (full)
    gemini_analysis: Optional[Dict[str, Any]] = None
    ai_recommendation: Optional[str] = None
    ai_match_score: Optional[float] = None
    ai_strengths: List[str]
    ai_weaknesses: List[str]
    ai_red_flags: List[str]
    ai_standout_features: List[str]
    interview_questions: List[Dict[str, str]]
    development_roadmap: Optional[Dict[str, Any]] = None
    
    # Context
    screening_type: str
    job_title: str
    job_requirements_snapshot: Optional[Dict[str, Any]] = None
    
    # Metadata
    analysis_version: str
    analysis_completed: bool
    
    # Timestamps
    screened_at: datetime
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class BulkScreeningResultResponse(BaseModel):
    """Response for bulk screening"""
    success: bool
    total_processed: int
    job_config_id: str
    job_title: str
    screening_results: List[Dict[str, Any]]
    summary: Dict[str, Any]
    timestamp: str


class TopCandidateSchema(BaseModel):
    """Top candidate summary"""
    id: str
    candidate_name: str
    candidate_email: str
    overall_score: float
    composite_score: float
    ranking: Optional[int] = None
    recommendation: str
    matched_required_skills: List[str]
    total_experience_years: float
    education_level: str
    
    class Config:
        from_attributes = True


# ==================== List & Filter Schemas ====================

class ScreeningResultListQuery(BaseModel):
    """Query parameters for listing screening results"""
    job_config_id: Optional[str] = None
    candidate_id: Optional[str] = None
    min_score: Optional[float] = Field(None, ge=0, le=100)
    recommendation: Optional[str] = None
    limit: int = Field(50, ge=1, le=100)
    skip: int = Field(0, ge=0)


class JobConfigListQuery(BaseModel):
    """Query parameters for listing job configs"""
    created_by: Optional[str] = None
    is_active: bool = True
    limit: int = Field(50, ge=1, le=100)
    skip: int = Field(0, ge=0)
