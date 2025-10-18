"""
Resume Model
Resume storage and AI analysis results
"""

from beanie import Document, Indexed
from pydantic import Field
from datetime import datetime
from typing import Optional, List, Dict


class Resume(Document):
    """Resume model with AI analysis"""
    
    candidate_id: Indexed(str)  # type: ignore
    candidate_name: str
    candidate_email: str
    
    # File Information
    file_url: str
    file_name: str
    file_size: int  # in bytes
    file_type: str  # pdf, doc, docx
    
    # Parsed Resume Data (from AI parser)
    parsed_text: Optional[str] = None
    
    # Basic Info (extracted)
    extracted_name: Optional[str] = None
    extracted_email: Optional[str] = None
    extracted_phone: Optional[str] = None
    
    # Skills (extracted)
    extracted_skills: List[str] = []
    skill_categories: Optional[Dict[str, List[str]]] = {}
    
    # Experience (extracted)
    total_experience: Optional[float] = None  # in years
    experience_details: List[Dict] = []
    
    # Education (extracted)
    education_details: List[Dict] = []
    highest_education: Optional[str] = None
    
    # AI Analysis Results (from resume analyzer)
    ai_analysis_completed: bool = False
    ai_analysis_date: Optional[datetime] = None
    
    # Link to screening result
    screening_result_id: Optional[str] = None
    latest_job_config_id: Optional[str] = None
    
    # Scores
    overall_score: Optional[float] = None
    education_score: Optional[float] = None
    experience_score: Optional[float] = None
    skills_score: Optional[float] = None
    language_quality_score: Optional[float] = None
    domain_score: Optional[float] = None
    
    # AI Insights
    domain_detected: Optional[str] = None
    strengths: List[str] = []
    weaknesses: List[str] = []
    skill_gaps: List[str] = []
    recommendations: List[str] = []
    
    # Keyword Analysis
    keyword_density: Optional[Dict[str, float]] = {}
    matched_keywords: List[str] = []
    missing_keywords: List[str] = []
    
    # Version Control
    version: int = 1
    is_latest: bool = True
    previous_version_id: Optional[str] = None
    
    # Timestamps
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "resumes"
        indexes = [
            "candidate_id",
            "candidate_email",
            "ai_analysis_completed",
            [("candidate_id", 1), ("version", -1)]
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            datetime: lambda dt: dt.isoformat() if dt else None
        }
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "candidate_id": "507f1f77bcf86cd799439011",
                "candidate_name": "Alice Johnson",
                "candidate_email": "alice@example.com",
                "file_url": "/uploads/resumes/alice_resume.pdf",
                "file_name": "alice_resume.pdf",
                "file_size": 1024000,
                "file_type": "pdf",
                "extracted_skills": ["Python", "FastAPI", "MongoDB"],
                "overall_score": 85.5
            }
        }
    }
