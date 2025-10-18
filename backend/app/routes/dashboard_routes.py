"""
Dashboard Routes
Handles role-specific dashboard statistics and analytics
"""

from fastapi import APIRouter, Depends
from typing import Annotated

from ..controllers.dashboard_controller import DashboardController
from ..middleware.auth import get_current_user, require_admin, require_hr_or_admin
from ..models.user import User
from ..models.user import UserRole
from ..utils.responses import success_response

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/admin",
    response_model=dict,
    summary="Get admin dashboard",
    description="Get comprehensive dashboard for admin users",
    dependencies=[Depends(require_admin)]
)
async def get_admin_dashboard():
    """
    Get comprehensive admin dashboard.
    
    Includes:
    - Employee statistics (total, active, by department, by type, new joiners)
    - Recruitment pipeline (jobs, applications, interviews)
    - Attendance overview (current month)
    - Payroll summary (current month)
    - Performance reviews status
    - AI usage statistics (last 30 days)
    """
    dashboard = await DashboardController.get_admin_dashboard()
    return success_response(
        data=dashboard,
        message="Admin dashboard retrieved successfully"
    )


@router.get(
    "/hr",
    response_model=dict,
    summary="Get HR dashboard",
    description="Get dashboard for HR users (focus on recruitment)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def get_hr_dashboard():
    """
    Get HR dashboard focused on recruitment.
    
    Includes:
    - Job postings (total, open, closed, by department)
    - Applications (total, by status, recent applications)
    - Interviews (scheduled, completed, cancelled, today's, this week's)
    - Candidates (total, recent)
    - Hiring metrics (offers sent, new employees)
    """
    dashboard = await DashboardController.get_hr_dashboard()
    return success_response(
        data=dashboard,
        message="HR dashboard retrieved successfully"
    )


@router.get(
    "/manager",
    response_model=dict,
    summary="Get manager dashboard",
    description="Get dashboard for manager users (focus on team management)"
)
async def get_manager_dashboard(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get manager dashboard focused on team management.
    
    Includes:
    - Team statistics (size, active members, by department/type)
    - Team attendance (current month: present, absent, late, hours)
    - Performance reviews (pending, submitted, completed, average rating)
    - Team payroll (current month: total, processed count)
    """
    # Verify user has manager role
    if current_user.role not in [UserRole.MANAGER, UserRole.ADMIN]:
        from ..utils.exceptions import UnauthorizedException
        raise UnauthorizedException("Access restricted to managers")
    
    dashboard = await DashboardController.get_manager_dashboard(str(current_user.id))
    return success_response(
        data=dashboard,
        message="Manager dashboard retrieved successfully"
    )


@router.get(
    "/employee",
    response_model=dict,
    summary="Get employee dashboard",
    description="Get dashboard for employee users (personal view)"
)
async def get_employee_dashboard(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get employee dashboard with personal information.
    
    Includes:
    - Employee information (ID, name, department, designation, manager, etc.)
    - Attendance (current month: present, absent, late, hours, percentage)
    - Payroll (current month salary, history for last 3 months)
    - Performance (total reviews, pending acknowledgement, latest review)
    """
    dashboard = await DashboardController.get_employee_dashboard(str(current_user.id))
    return success_response(
        data=dashboard,
        message="Employee dashboard retrieved successfully"
    )


@router.get(
    "/candidate",
    response_model=dict,
    summary="Get candidate dashboard",
    description="Get dashboard for candidate users"
)
async def get_candidate_dashboard(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get candidate dashboard.
    
    Includes:
    - Candidate information (name, email, phone, location, experience, profile completion)
    - Applications (total, by status, recent)
    - Interviews (total, scheduled, completed, upcoming, next interview details)
    - Job opportunities (available jobs count)
    """
    # Verify user has candidate role
    if current_user.role != UserRole.CANDIDATE and current_user.role != UserRole.ADMIN:
        from ..utils.exceptions import UnauthorizedException
        raise UnauthorizedException("Access restricted to candidates")
    
    dashboard = await DashboardController.get_candidate_dashboard(str(current_user.id))
    return success_response(
        data=dashboard,
        message="Candidate dashboard retrieved successfully"
    )


@router.get(
    "",
    response_model=dict,
    summary="Get role-based dashboard",
    description="Get appropriate dashboard based on user role"
)
async def get_dashboard(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get dashboard appropriate for current user's role.
    
    Automatically routes to the correct dashboard:
    - Admin → Admin dashboard
    - HR → HR dashboard
    - Manager → Manager dashboard
    - Employee → Employee dashboard
    - Candidate → Candidate dashboard
    """
    if current_user.role == UserRole.ADMIN:
        dashboard = await DashboardController.get_admin_dashboard()
        dashboard_type = "admin"
    elif current_user.role == UserRole.HR:
        dashboard = await DashboardController.get_hr_dashboard()
        dashboard_type = "hr"
    elif current_user.role == UserRole.MANAGER:
        dashboard = await DashboardController.get_manager_dashboard(str(current_user.id))
        dashboard_type = "manager"
    elif current_user.role == UserRole.EMPLOYEE:
        dashboard = await DashboardController.get_employee_dashboard(str(current_user.id))
        dashboard_type = "employee"
    elif current_user.role == UserRole.CANDIDATE:
        dashboard = await DashboardController.get_candidate_dashboard(str(current_user.id))
        dashboard_type = "candidate"
    else:
        from ..utils.exceptions import BadRequestException
        raise BadRequestException("Invalid user role")
    
    return success_response(
        data={
            "dashboard_type": dashboard_type,
            "data": dashboard
        },
        message=f"{dashboard_type.capitalize()} dashboard retrieved successfully"
    )
