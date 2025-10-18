"""
Manager Routes
Handles manager-specific operations (team management, approvals)
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional
from datetime import datetime

from ..controllers.manager_controller import ManagerController
from ..schemas.employee_schemas import EmployeeResponse, EmployeeListResponse
from ..schemas.performance_schemas import PerformanceResponse
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user
from ..models.user import User
from ..models.employee import EmploymentStatus
from ..utils.responses import success_response

router = APIRouter(prefix="/manager", tags=["Manager"])


@router.get(
    "/team",
    response_model=dict,
    summary="Get team members",
    description="Get all team members reporting to current manager"
)
async def get_team_members(
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[EmploymentStatus] = Query(None, description="Filter by employee status")
):
    """
    Get all employees reporting to the current manager.
    
    Filter by status: ACTIVE, ON_LEAVE, TERMINATED
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await ManagerController.get_team_members(
        manager_id=str(current_user.id),
        pagination=pagination,
        status=status
    )
    return success_response(
        data=result.model_dump(),
        message="Team members retrieved successfully"
    )


@router.get(
    "/team/{employee_id}",
    response_model=dict,
    summary="Get team member details",
    description="Get detailed information about a team member"
)
async def get_team_member_details(
    employee_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get detailed information about a team member.
    
    - Verifies manager has authority over the employee
    """
    employee = await ManagerController.get_team_member_details(
        manager_id=str(current_user.id),
        employee_id=employee_id
    )
    return success_response(
        data=employee.model_dump(),
        message="Team member details retrieved successfully"
    )


@router.get(
    "/team/attendance-summary",
    response_model=dict,
    summary="Get team attendance summary",
    description="Get attendance summary for all team members"
)
async def get_team_attendance_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    start_date: datetime = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: datetime = Query(..., description="End date (YYYY-MM-DD)")
):
    """
    Get attendance summary for all team members within date range.
    
    Returns:
    - Individual team member attendance statistics
    - Overall team attendance metrics
    - Present/absent/late counts
    - Total hours worked
    """
    summary = await ManagerController.get_team_attendance_summary(
        manager_id=str(current_user.id),
        start_date=start_date,
        end_date=end_date
    )
    return success_response(
        data=summary,
        message="Team attendance summary retrieved successfully"
    )


@router.get(
    "/pending-reviews",
    response_model=dict,
    summary="Get pending performance reviews",
    description="Get performance reviews pending completion by manager"
)
async def get_pending_reviews(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get all performance reviews in DRAFT status where current user is the reviewer.
    
    Returns reviews sorted by review period end date.
    """
    reviews = await ManagerController.get_pending_performance_reviews(str(current_user.id))
    return success_response(
        data=[review.model_dump() for review in reviews],
        message="Pending reviews retrieved successfully"
    )


@router.get(
    "/statistics",
    response_model=dict,
    summary="Get team statistics",
    description="Get comprehensive statistics for manager's team"
)
async def get_team_statistics(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get comprehensive team statistics.
    
    Returns:
    - Team size and composition
    - Breakdown by department and employment type
    - Pending performance reviews count
    - Average team performance rating
    - Current month attendance statistics
    """
    stats = await ManagerController.get_team_statistics(str(current_user.id))
    return success_response(
        data=stats,
        message="Team statistics retrieved successfully"
    )


@router.get(
    "/team/payroll-summary",
    response_model=dict,
    summary="Get team payroll summary",
    description="Get payroll summary for all team members"
)
async def get_team_payroll_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    year: int = Query(..., ge=2000, le=2100, description="Year")
):
    """
    Get payroll summary for all team members for a specific month.
    
    Returns:
    - Individual team member payroll status
    - Total team payroll amount
    - Processed and pending counts
    """
    summary = await ManagerController.get_team_payroll_summary(
        manager_id=str(current_user.id),
        month=month,
        year=year
    )
    return success_response(
        data=summary,
        message="Team payroll summary retrieved successfully"
    )
