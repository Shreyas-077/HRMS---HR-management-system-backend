"""
Dashboard Pydantic schemas for role-specific dashboards
"""

from typing import Optional, List, Dict
from datetime import datetime, date
from pydantic import BaseModel, Field
from decimal import Decimal


class AdminDashboardResponse(BaseModel):
    """Schema for admin dashboard"""
    # Employee Statistics
    total_employees: int = Field(default=0)
    active_employees: int = Field(default=0)
    employees_on_leave: int = Field(default=0)
    new_joiners_this_month: int = Field(default=0)
    employees_by_department: Dict[str, int] = Field(default_factory=dict)
    
    # Recruitment Statistics
    total_jobs: int = Field(default=0)
    open_jobs: int = Field(default=0)
    total_applications: int = Field(default=0)
    applications_this_month: int = Field(default=0)
    pending_screenings: int = Field(default=0)
    upcoming_interviews: int = Field(default=0)
    offers_pending: int = Field(default=0)
    
    # Attendance Overview
    today_attendance_rate: Decimal = Field(default=Decimal("0.0"))
    month_attendance_rate: Decimal = Field(default=Decimal("0.0"))
    late_arrivals_today: int = Field(default=0)
    
    # Payroll Overview
    pending_payrolls: int = Field(default=0)
    payrolls_this_month: int = Field(default=0)
    total_payroll_amount: Decimal = Field(default=Decimal("0.0"))
    
    # Performance Overview
    pending_reviews: int = Field(default=0)
    completed_reviews_this_quarter: int = Field(default=0)
    
    # AI Usage Statistics
    ai_requests_today: int = Field(default=0)
    ai_requests_this_month: int = Field(default=0)
    ai_success_rate: Decimal = Field(default=Decimal("0.0"))
    
    # System Health
    total_users: int = Field(default=0)
    active_users: int = Field(default=0)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HRDashboardResponse(BaseModel):
    """Schema for HR dashboard"""
    # Recruitment Pipeline
    total_jobs: int = Field(default=0)
    open_jobs: int = Field(default=0)
    draft_jobs: int = Field(default=0)
    
    total_applications: int = Field(default=0)
    new_applications: int = Field(default=0)
    applications_pending_screening: int = Field(default=0)
    shortlisted_candidates: int = Field(default=0)
    rejected_applications: int = Field(default=0)
    
    total_candidates: int = Field(default=0)
    new_candidates_this_month: int = Field(default=0)
    
    # Interview Management
    total_interviews: int = Field(default=0)
    upcoming_interviews: int = Field(default=0)
    today_interviews: int = Field(default=0)
    pending_evaluations: int = Field(default=0)
    
    # Offer Management
    offers_sent: int = Field(default=0)
    offers_accepted: int = Field(default=0)
    offers_rejected: int = Field(default=0)
    offers_pending: int = Field(default=0)
    
    # Employee Management
    total_employees: int = Field(default=0)
    new_joiners_this_month: int = Field(default=0)
    employees_leaving_this_month: int = Field(default=0)
    
    # AI Screening Metrics
    resumes_screened_by_ai: int = Field(default=0)
    average_ai_screening_score: Decimal = Field(default=Decimal("0.0"))
    interviews_evaluated_by_ai: int = Field(default=0)
    
    # Quick Stats by Department
    applications_by_department: Dict[str, int] = Field(default_factory=dict)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ManagerDashboardResponse(BaseModel):
    """Schema for manager dashboard"""
    manager_id: str
    manager_name: str
    
    # Team Overview
    total_team_members: int = Field(default=0)
    active_team_members: int = Field(default=0)
    team_on_leave_today: int = Field(default=0)
    
    # Team Attendance
    team_present_today: int = Field(default=0)
    team_absent_today: int = Field(default=0)
    team_attendance_rate: Decimal = Field(default=Decimal("0.0"))
    pending_leave_approvals: int = Field(default=0)
    
    # Performance Management
    pending_performance_reviews: int = Field(default=0)
    completed_reviews_this_quarter: int = Field(default=0)
    team_average_rating: Decimal = Field(default=Decimal("0.0"))
    
    # Recruitment Support
    team_open_positions: int = Field(default=0)
    pending_interview_evaluations: int = Field(default=0)
    upcoming_interviews: int = Field(default=0)
    
    # Team Members List
    team_members: List[Dict] = Field(default_factory=list, description="Basic info of team members")
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class EmployeeDashboardResponse(BaseModel):
    """Schema for employee dashboard"""
    employee_id: str
    employee_name: str
    department: str
    designation: str
    
    # Personal Info
    date_of_joining: date
    years_of_service: Decimal
    manager_name: Optional[str] = None
    
    # Attendance Summary
    attendance_this_month: Dict[str, int] = Field(default_factory=dict)
    attendance_percentage: Decimal = Field(default=Decimal("0.0"))
    late_arrivals_this_month: int = Field(default=0)
    total_hours_this_month: Decimal = Field(default=Decimal("0.0"))
    
    # Leave Information
    total_leave_days: int = Field(default=0)
    used_leave_days: int = Field(default=0)
    remaining_leave_days: int = Field(default=0)
    pending_leave_requests: int = Field(default=0)
    
    # Payroll Summary
    last_payroll: Optional[Dict] = Field(None, description="Last payroll summary")
    ytd_earnings: Decimal = Field(default=Decimal("0.0"))
    
    # Performance
    last_review: Optional[Dict] = Field(None, description="Last performance review summary")
    pending_acknowledgements: int = Field(default=0)
    
    # Upcoming Events
    upcoming_reviews: List[Dict] = Field(default_factory=list)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class CandidateDashboardResponse(BaseModel):
    """Schema for candidate dashboard"""
    candidate_id: str
    candidate_name: str
    email: str
    status: str
    
    # Profile Completeness
    profile_completed: bool
    profile_completion_percentage: Decimal = Field(default=Decimal("0.0"))
    missing_fields: List[str] = Field(default_factory=list)
    
    # Application Status
    total_applications: int = Field(default=0)
    active_applications: int = Field(default=0)
    applications_under_review: int = Field(default=0)
    rejected_applications: int = Field(default=0)
    
    # Interview Status
    total_interviews: int = Field(default=0)
    upcoming_interviews: int = Field(default=0)
    completed_interviews: int = Field(default=0)
    next_interview: Optional[Dict] = Field(None, description="Next scheduled interview details")
    
    # Offers
    pending_offers: int = Field(default=0)
    accepted_offers: int = Field(default=0)
    
    # Resume Status
    resumes_uploaded: int = Field(default=0)
    latest_resume: Optional[Dict] = Field(None, description="Latest resume info")
    ai_screening_score: Optional[Decimal] = None
    
    # Available Jobs
    recommended_jobs: List[Dict] = Field(default_factory=list, description="Jobs matching candidate profile")
    new_job_postings: int = Field(default=0)
    
    # Recent Activity
    recent_applications: List[Dict] = Field(default_factory=list)
    recent_interviews: List[Dict] = Field(default_factory=list)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DashboardDateRangeRequest(BaseModel):
    """Schema for dashboard date range filter"""
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class QuickStatsResponse(BaseModel):
    """Schema for quick statistics"""
    label: str
    value: int
    change: Optional[Decimal] = Field(None, description="Percentage change from previous period")
    trend: Optional[str] = Field(None, pattern="^(up|down|stable)$")
