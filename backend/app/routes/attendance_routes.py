"""
Attendance Routes
Handles attendance tracking and reporting
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional
from datetime import datetime

from ..controllers.attendance_controller import AttendanceController
from ..schemas.attendance_schemas import (
    AttendanceCheckIn,
    AttendanceCheckOut,
    AttendanceCreate,
    AttendanceUpdate,
    AttendanceResponse,
    AttendanceSummary
)
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user, require_hr_or_admin
from ..models.user import User
from ..utils.responses import success_response

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post(
    "/check-in",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Check in",
    description="Record employee check-in"
)
async def check_in(
    request: AttendanceCheckIn,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Record employee check-in.
    
    - Automatically detects late arrivals (after 9:00 AM)
    - Prevents duplicate check-ins for the same day
    - Records location if provided
    """
    attendance = await AttendanceController.check_in(request, str(current_user.id))
    return success_response(
        data=attendance.model_dump(),
        message="Check-in recorded successfully"
    )


@router.post(
    "/check-out",
    response_model=dict,
    summary="Check out",
    description="Record employee check-out"
)
async def check_out(
    request: AttendanceCheckOut,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Record employee check-out.
    
    - Automatically calculates total hours worked
    - Requires valid check-in for the same day
    """
    attendance = await AttendanceController.check_out(request, str(current_user.id))
    return success_response(
        data=attendance.model_dump(),
        message="Check-out recorded successfully"
    )


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create attendance record",
    description="Create attendance record manually (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def create_attendance(request: AttendanceCreate):
    """
    Create attendance record manually (Admin/HR only).
    
    - Automatically calculates total hours if check-in and check-out times provided
    - Prevents duplicate records for same employee and date
    """
    attendance = await AttendanceController.create_attendance(request)
    return success_response(
        data=attendance.model_dump(),
        message="Attendance record created successfully"
    )


@router.put(
    "/{attendance_id}",
    response_model=dict,
    summary="Update attendance record",
    description="Update attendance record (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def update_attendance(
    attendance_id: str,
    request: AttendanceUpdate
):
    """
    Update attendance record.
    
    - Recalculates total hours if times are changed
    """
    attendance = await AttendanceController.update_attendance(attendance_id, request)
    return success_response(
        data=attendance.model_dump(),
        message="Attendance record updated successfully"
    )


@router.get(
    "/{attendance_id}",
    response_model=dict,
    summary="Get attendance record",
    description="Get attendance record by ID"
)
async def get_attendance(
    attendance_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get attendance record by ID.
    
    Includes employee name.
    """
    attendance = await AttendanceController.get_attendance(attendance_id)
    return success_response(
        data=attendance.model_dump(),
        message="Attendance record retrieved successfully"
    )


@router.get(
    "/employee/{employee_id}",
    response_model=dict,
    summary="Get employee attendance",
    description="Get attendance records for an employee"
)
async def get_employee_attendance(
    employee_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    start_date: Optional[datetime] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[datetime] = Query(None, description="End date (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):
    """
    Get attendance records for an employee within date range.
    
    Returns records sorted by date (most recent first).
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await AttendanceController.get_employee_attendance(
        employee_id=employee_id,
        pagination=pagination,
        start_date=start_date.date() if start_date else None,
        end_date=end_date.date() if end_date else None
    )
    return success_response(
        data=result.model_dump(),
        message="Attendance records retrieved successfully"
    )


@router.get(
    "/employee/{employee_id}/summary",
    response_model=dict,
    summary="Get attendance summary",
    description="Get monthly attendance summary for an employee"
)
async def get_attendance_summary(
    employee_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    year: int = Query(..., ge=2000, le=2100, description="Year")
):
    """
    Get comprehensive monthly attendance summary for an employee.
    
    Returns:
    - Present/Absent/Half-day/Leave/Holiday counts
    - Late arrivals count
    - Total hours worked
    - Average hours per day
    - Attendance percentage
    """
    summary = await AttendanceController.get_attendance_summary(
        employee_id=employee_id,
        month=month,
        year=year
    )
    return success_response(
        data=summary.model_dump(),
        message="Attendance summary retrieved successfully"
    )


