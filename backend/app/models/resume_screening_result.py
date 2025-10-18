"""
Resume Screening Result Model
Stores AI analysis results for resume screening
"""

from beanie import Document, Indexed
from pydantic import Field
from datetime import datetime
from typing import Optional, List, Dict, Any


class ResumeScreeningResult(Document):
    """Resume screening and AI analysis results"""
    
    # References
    resume_id: Indexed(str)  # type: ignore
    candidate_id: Indexed(str)  # type: ignore
    job_config_id: Optional[str] = None  # Link to JobScreeningConfig
    
    # Candidate Information
    candidate_name: str
    candidate_email: str
    
    # File Information
    file_name: str
    file_path: str
    
    # Overall Scores
    overall_score: float = Field(default=0.0, ge=0, le=100)
    composite_score: float = Field(default=0.0, ge=0, le=100)  # Weighted score for ranking
    
    # Component Scores
    education_score: float = Field(default=0.0, ge=0, le=100)
    experience_score: float = Field(default=0.0, ge=0, le=100)
    skills_score: float = Field(default=0.0, ge=0, le=100)
    domain_score: float = Field(default=0.0, ge=0, le=100)
    language_score: float = Field(default=0.0, ge=0, le=100)
    keyword_coverage: float = Field(default=0.0, ge=0, le=100)
    
    # Parsed Resume Data
    extracted_skills: List[str] = []
    skill_categories: Dict[str, List[str]] = {}
    total_experience_years: float = 0.0
    education_level: str = "Not specified"
    primary_domain: str = "General"
    domain_confidence: float = 0.0
    
    # Skill Analysis
    matched_required_skills: List[str] = []
    matched_optional_skills: List[str] = []
    missing_required_skills: List[str] = []
    matched_keywords: List[str] = []
    missing_keywords: List[str] = []
    
    # Recommendation
    recommendation: str = "REVIEW"  # STRONG_YES, YES, MAYBE, NO, REVIEW
    ranking: Optional[int] = None  # Position in screening results
    
    # Experience & Education Details
    experience_details: List[Dict[str, Any]] = []
    education_details: List[Dict[str, Any]] = []
    
    # Detailed Component Scores (for analysis)
    detailed_scores: Dict[str, Any] = {}
    
    # AI Analysis (Gemini)
    gemini_analysis: Optional[Dict[str, Any]] = None
    ai_recommendation: Optional[str] = None
    ai_match_score: Optional[float] = None
    ai_strengths: List[str] = []
    ai_weaknesses: List[str] = []
    ai_red_flags: List[str] = []
    ai_standout_features: List[str] = []
    
    # Interview Questions (AI-generated)
    interview_questions: List[Dict[str, str]] = []  # [{"category": "...", "question": "..."}]
    
    # Development Roadmap (AI-generated)
    development_roadmap: Optional[Dict[str, Any]] = None
    
    # Full Analysis Data (stored as JSON for reference)
    full_analysis_data: Optional[Dict[str, Any]] = None
    
    # Screening Context
    screening_type: str = "single"  # single, bulk
    job_title: str = ""
    job_requirements_snapshot: Optional[Dict[str, Any]] = None
    
    # Metadata
    analysis_version: str = "1.0"
    analysis_completed: bool = True
    analysis_error: Optional[str] = None
    
    # Timestamps
    screened_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "resume_screening_results"
        indexes = [
            "resume_id",
            "candidate_id",
            "job_config_id",
            "recommendation",
            [("overall_score", -1)],
            [("composite_score", -1)],
            [("job_config_id", 1), ("composite_score", -1)],
            [("screened_at", -1)]
        ]
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "resume_id": "507f1f77bcf86cd799439011",
                "candidate_id": "507f1f77bcf86cd799439012",
                "job_config_id": "507f1f77bcf86cd799439013",
                "candidate_name": "Alice Johnson",
                "candidate_email": "alice@example.com",
                "file_name": "alice_resume.pdf",
                "file_path": "/uploads/resumes/alice_resume.pdf",
                "overall_score": 85.5,
                "composite_score": 88.3,
                "education_score": 90.0,
                "experience_score": 85.0,
                "skills_score": 80.0,
                "domain_score": 92.0,
                "language_score": 88.0,
                "keyword_coverage": 75.0,
                "recommendation": "STRONG_YES",
                "ranking": 1,
                "job_title": "Senior Software Engineer"
            }
        }
    }
