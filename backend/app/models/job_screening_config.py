"""
Job Screening Configuration Model
Stores job requirements for resume screening
"""

from beanie import Document
from pydantic import Field
from datetime import datetime
from typing import Optional, List, Dict


class JobScreeningConfig(Document):
    """Job screening configuration model"""
    
    # Job Details
    job_title: str
    job_description: str
    
    # Job Reference (optional link to Job model)
    job_id: Optional[str] = None
    
    # Skills
    required_skills: List[str] = []
    optional_skills: List[str] = []
    custom_keywords: List[str] = []
    
    # Requirements
    required_education_level: int = Field(default=3, ge=1, le=5)  # 1=High School, 5=PhD
    required_experience_years: float = Field(default=0, ge=0)
    target_domain: str = "IT"  # IT, Marketing, Finance, etc.
    
    # Screening Settings
    use_gemini_ai: bool = False
    gemini_api_key: Optional[str] = None
    
    # Weights for scoring (optional customization)
    scoring_weights: Optional[Dict[str, float]] = {
        'education': 0.20,
        'experience': 0.30,
        'skills': 0.20,
        'domain': 0.20,
        'language': 0.10
    }
    
    # Metadata
    created_by: str  # User ID who created this config
    is_active: bool = True
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "job_screening_configs"
        indexes = [
            "job_id",
            "created_by",
            "is_active",
            [("job_title", 1), ("created_at", -1)]
        ]
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "job_title": "Senior Software Engineer",
                "job_description": "We are seeking a highly skilled Senior Software Engineer...",
                "job_id": "507f1f77bcf86cd799439011",
                "required_skills": ["Python", "JavaScript", "React", "Node.js"],
                "optional_skills": ["Docker", "Kubernetes", "AWS"],
                "custom_keywords": ["agile", "scrum", "ci/cd"],
                "required_education_level": 3,
                "required_experience_years": 5,
                "target_domain": "IT",
                "use_gemini_ai": True,
                "created_by": "507f1f77bcf86cd799439011"
            }
        }
    }
