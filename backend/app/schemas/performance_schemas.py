"""
Performance model Pydantic schemas for request/response validation
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal

from app.models.performance import ReviewPeriod, PerformanceRating


class PerformanceGoal(BaseModel):
    """Performance goal schema"""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    achieved: bool = Field(default=False)


class PerformanceBase(BaseModel):
    """Base performance review schema"""
    employee_id: str = Field(..., description="Employee being reviewed")
    reviewer_id: str = Field(..., description="Manager/reviewer ID")
    review_period: ReviewPeriod = Field(...)
    review_date: date = Field(...)


class PerformanceCreate(PerformanceBase):
    """Schema for creating performance review"""
    period_start_date: date = Field(...)
    period_end_date: date = Field(...)
    
    # Ratings (1-5 scale)
    quality_of_work: int = Field(..., ge=1, le=5)
    productivity: int = Field(..., ge=1, le=5)
    communication: int = Field(..., ge=1, le=5)
    teamwork: int = Field(..., ge=1, le=5)
    initiative: int = Field(..., ge=1, le=5)
    attendance_punctuality: int = Field(..., ge=1, le=5)
    technical_skills: int = Field(..., ge=1, le=5)
    
    goals: Optional[List[PerformanceGoal]] = None
    achievements: Optional[List[str]] = Field(None, description="Key achievements")
    strengths: Optional[List[str]] = Field(None, description="Strengths identified")
    areas_for_improvement: Optional[List[str]] = Field(None, description="Improvement areas")
    training_needs: Optional[List[str]] = Field(None, description="Training recommendations")
    comments: Optional[str] = Field(None, max_length=2000)
    action_items: Optional[List[str]] = Field(None, description="Action items")
    next_review_date: Optional[date] = None


class PerformanceUpdate(BaseModel):
    """Schema for updating performance review"""
    review_date: Optional[date] = None
    
    quality_of_work: Optional[int] = Field(None, ge=1, le=5)
    productivity: Optional[int] = Field(None, ge=1, le=5)
    communication: Optional[int] = Field(None, ge=1, le=5)
    teamwork: Optional[int] = Field(None, ge=1, le=5)
    initiative: Optional[int] = Field(None, ge=1, le=5)
    attendance_punctuality: Optional[int] = Field(None, ge=1, le=5)
    technical_skills: Optional[int] = Field(None, ge=1, le=5)
    
    overall_rating: Optional[PerformanceRating] = None
    goals: Optional[List[PerformanceGoal]] = None
    achievements: Optional[List[str]] = None
    strengths: Optional[List[str]] = None
    areas_for_improvement: Optional[List[str]] = None
    training_needs: Optional[List[str]] = None
    comments: Optional[str] = Field(None, max_length=2000)
    action_items: Optional[List[str]] = None
    next_review_date: Optional[date] = None
    
    employee_acknowledged: Optional[bool] = None
    employee_comments: Optional[str] = Field(None, max_length=1000)


class PerformanceResponse(PerformanceBase):
    """Schema for performance review response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Review record ID")
    employee_name: Optional[str] = None
    reviewer_name: Optional[str] = None
    
    period_start_date: date
    period_end_date: date
    
    quality_of_work: int
    productivity: int
    communication: int
    teamwork: int
    initiative: int
    attendance_punctuality: int
    technical_skills: int
    average_rating: Decimal
    overall_rating: PerformanceRating
    
    goals: Optional[List[PerformanceGoal]] = None
    achievements: Optional[List[str]] = None
    strengths: Optional[List[str]] = None
    areas_for_improvement: Optional[List[str]] = None
    training_needs: Optional[List[str]] = None
    comments: Optional[str] = None
    action_items: Optional[List[str]] = None
    next_review_date: Optional[date] = None
    
    employee_acknowledged: bool
    employee_acknowledged_at: Optional[datetime] = None
    employee_comments: Optional[str] = None
    
    created_at: datetime
    updated_at: Optional[datetime] = None


class PerformanceListResponse(BaseModel):
    """Schema for performance review list item"""
    id: str
    employee_id: str
    employee_name: Optional[str] = None
    reviewer_name: Optional[str] = None
    review_period: ReviewPeriod
    review_date: date
    overall_rating: PerformanceRating
    average_rating: Decimal
    employee_acknowledged: bool


class PerformanceFilter(BaseModel):
    """Schema for performance review filters"""
    employee_id: Optional[str] = None
    reviewer_id: Optional[str] = None
    review_period: Optional[ReviewPeriod] = None
    overall_rating: Optional[PerformanceRating] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class EmployeeAcknowledgement(BaseModel):
    """Schema for employee acknowledgement"""
    employee_comments: Optional[str] = Field(None, max_length=1000)


class PerformanceStatistics(BaseModel):
    """Performance statistics"""
    total_reviews: int = Field(default=0)
    average_rating: Decimal = Field(default=Decimal("0.0"))
    by_rating: dict = Field(default_factory=dict)
    pending_acknowledgements: int = Field(default=0)
