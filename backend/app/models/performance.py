"""
Performance Model
Employee performance reviews and ratings
"""

from beanie import Document
from pydantic import Field
from datetime import datetime, date
from typing import Optional, List, Dict
from enum import Enum


class ReviewPeriod(str, Enum):
    """Review period enum"""
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    HALF_YEARLY = "half_yearly"
    ANNUAL = "annual"


class PerformanceRating(str, Enum):
    """Performance rating enum"""
    OUTSTANDING = "outstanding"
    EXCEEDS_EXPECTATIONS = "exceeds_expectations"
    MEETS_EXPECTATIONS = "meets_expectations"
    NEEDS_IMPROVEMENT = "needs_improvement"
    UNSATISFACTORY = "unsatisfactory"



class ReviewStatus(str, Enum):
    """Review status enum"""
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    COMPLETED = "completed"


class ReviewStatus(str, Enum):
    """Review status enum"""
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    COMPLETED = "completed"

class Performance(Document):
    """Performance review model"""
    
    employee_id: str = Field(..., index=True)
    employee_name: str
    employee_code: str
    reviewer_id: str  # Manager/HR who conducted review
    reviewer_name: str
    
    # Review Status
    status: ReviewStatus = Field(default=ReviewStatus.DRAFT)
    
    # Review Status
    status: ReviewStatus = Field(default=ReviewStatus.DRAFT)
    
    # Review Period
    review_period: ReviewPeriod
    review_start_date: date
    review_end_date: date
    review_date: date = Field(default_factory=date.today)
    
    # Ratings (1-5 scale)
    overall_rating: float = Field(..., ge=1, le=5)
    technical_skills_rating: Optional[float] = Field(None, ge=1, le=5)
    communication_rating: Optional[float] = Field(None, ge=1, le=5)
    teamwork_rating: Optional[float] = Field(None, ge=1, le=5)
    leadership_rating: Optional[float] = Field(None, ge=1, le=5)
    problem_solving_rating: Optional[float] = Field(None, ge=1, le=5)
    time_management_rating: Optional[float] = Field(None, ge=1, le=5)
    
    # Performance category
    performance_category: PerformanceRating
    
    # Goals and Achievements
    goals_set: List[str] = []
    goals_achieved: List[str] = []
    achievements: List[str] = []
    
    # Strengths and Areas for Improvement
    strengths: List[str] = []
    areas_for_improvement: List[str] = []
    
    # Feedback
    reviewer_comments: Optional[str] = None
    employee_comments: Optional[str] = None
    
    # Future Goals
    future_goals: List[str] = []
    training_recommendations: List[str] = []
    
    # Action Items
    action_items: List[Dict[str, str]] = []  # [{"action": "...", "deadline": "..."}]
    
    # Acknowledgement
    is_acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "performance_reviews"
        indexes = [
            "employee_id",
            "reviewer_id",
            "review_period",
            [("employee_id", 1), ("review_date", -1)]
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            date: lambda v: datetime.combine(v, datetime.min.time()) if v else None
        }
    
    class Config:
        json_schema_extra = {
            "example": {
                "employee_id": "507f1f77bcf86cd799439011",
                "employee_name": "John Doe",
                "employee_code": "EMP001",
                "reviewer_id": "507f1f77bcf86cd799439012",
                "reviewer_name": "Jane Smith",
                "review_period": "quarterly",
                "overall_rating": 4.5,
                "performance_category": "exceeds_expectations"
            }
        }
