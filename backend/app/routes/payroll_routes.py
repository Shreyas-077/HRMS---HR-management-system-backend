"""
Payroll Routes
Handles payroll processing and salary management
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional

from ..controllers.payroll_controller import PayrollController
from ..schemas.payroll_schemas import (
    PayrollCreate,
    PayrollUpdate,
    PayrollResponse,
    PayslipResponse,
    BulkPayrollProcess,
    BulkPayrollProcess
)
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user, require_admin, require_hr_or_admin
from ..models.user import User
from ..utils.responses import success_response

router = APIRouter(prefix="/payroll", tags=["Payroll"])


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create payroll record",
    description="Create payroll record for an employee (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def create_payroll(
    request: PayrollCreate,
    current_user: User = Depends(get_current_user)
):
    """
    Create payroll record for an employee.
    
    - Automatically calculates gross and net salary
    - Prevents duplicate payroll for same employee in same month
    - Status starts as DRAFT
    """
    payroll = await PayrollController.create_payroll(request, str(current_user.id))
    return success_response(
        data=payroll.model_dump(),
        message="Payroll record created successfully"
    )


@router.put(
    "/{payroll_id}",
    response_model=dict,
    summary="Update payroll record",
    description="Update payroll record (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def update_payroll(
    payroll_id: str,
    request: PayrollUpdate
):
    """
    Update payroll record.
    
    - Recalculates totals automatically
    - Cannot update payroll that is already PAID
    """
    payroll = await PayrollController.update_payroll(payroll_id, request)
    return success_response(
        data=payroll.model_dump(),
        message="Payroll record updated successfully"
    )


@router.post(
    "/{payroll_id}/process",
    response_model=dict,
    summary="Process payroll",
    description="Mark payroll as processed (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def process_payroll(
    payroll_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Process payroll (mark as PROCESSED).
    
    Status workflow: DRAFT → PROCESSED → PAID
    """
    payroll = await PayrollController.process_payroll(payroll_id, str(current_user.id))
    return success_response(
        data=payroll.model_dump(),
        message="Payroll processed successfully"
    )


@router.post(
    "/{payroll_id}/mark-paid",
    response_model=dict,
    summary="Mark payroll as paid",
    description="Mark payroll as paid (Admin only)",
    dependencies=[Depends(require_admin)]
)
async def mark_as_paid(payroll_id: str):
    """
    Mark payroll as PAID.
    
    Requires payroll to be in PROCESSED status first.
    """
    from datetime import date
    payroll = await PayrollController.mark_as_paid(payroll_id, date.today())
    return success_response(
        data=payroll.model_dump(),
        message="Payroll marked as paid successfully"
    )


@router.get(
    "/{payroll_id}",
    response_model=dict,
    summary="Get payroll record",
    description="Get payroll record by ID"
)
async def get_payroll(
    payroll_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get payroll record by ID.
    
    Includes employee name.
    """
    payroll = await PayrollController.get_payroll(payroll_id)
    return success_response(
        data=payroll.model_dump(),
        message="Payroll record retrieved successfully"
    )


@router.get(
    "/employee/{employee_id}",
    response_model=dict,
    summary="Get employee payroll history",
    description="Get all payroll records for an employee"
)
async def get_employee_payrolls(
    employee_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):
    """
    Get all payroll records for an employee.
    
    Returns records sorted by date (most recent first).
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await PayrollController.get_employee_payrolls(employee_id, pagination)
    return success_response(
        data=result.model_dump(),
        message="Payroll history retrieved successfully"
    )


@router.get(
    "/{payroll_id}/payslip",
    response_model=dict,
    summary="Generate payslip",
    description="Generate detailed payslip for a payroll record"
)
async def generate_payslip(
    payroll_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Generate detailed payslip.
    
    Includes:
    - Employee details
    - Earnings breakdown
    - Deductions breakdown
    - Attendance information
    - Company details
    """
    payslip = await PayrollController.generate_payslip(payroll_id)
    return success_response(
        data=payslip.model_dump(),
        message="Payslip generated successfully"
    )


@router.post(
    "/bulk-process",
    response_model=dict,
    summary="Bulk process payroll",
    description="Process payroll for multiple employees (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def bulk_process_payroll(
    request: BulkPayrollProcess,
    current_user: User = Depends(get_current_user)
):
    """
    Bulk process payroll for multiple employees.
    
    - Can process specific employees or all active employees
    - Optionally auto-calculates from attendance
    - Returns detailed results with success/failure for each employee
    - One employee failure doesn't stop processing others
    """
    result = await PayrollController.bulk_process_payroll(request, str(current_user.id))
    return success_response(
        data=result,
        message=f"Bulk payroll processing completed. Success: {result['successful']}, Failed: {result['failed']}"
    )
