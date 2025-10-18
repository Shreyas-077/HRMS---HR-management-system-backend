"""
Employee Routes
Handles employee management operations
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional

from ..controllers.employee_controller import EmployeeController
from ..schemas.employee_schemas import (
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeResponse,
    EmployeeListResponse
)
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user, require_admin, require_hr_or_admin
from ..models.user import User
from ..models.employee import EmploymentStatus, EmploymentType
from ..utils.responses import success_response

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create employee",
    description="Create a new employee record (HR/Admin only)"
)
async def create_employee(
    request: EmployeeCreate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Create a new employee record.
    
    Requires HR or Admin role.
    """
    employee = await EmployeeController.create_employee(request, str(current_user.id))
    return success_response(
        data=employee,
        message="Employee created successfully"
    )


@router.get(
    "",
    response_model=dict,
    summary="List employees",
    description="Get paginated list of employees with filters"
)
async def list_employees(
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    department: Optional[str] = Query(None, description="Filter by department"),
    designation: Optional[str] = Query(None, description="Filter by designation"),
    employment_type: Optional[EmploymentType] = Query(None, description="Filter by employment type"),
    status: Optional[EmploymentStatus] = Query(None, description="Filter by status"),
    manager_id: Optional[str] = Query(None, description="Filter by manager ID"),
    search: Optional[str] = Query(None, description="Search in name, email, employee_id")
):
    """
    Get list of employees with pagination and filters.
    
    Filters:
    - **department**: Engineering, HR, Finance, etc.
    - **designation**: Software Engineer, Manager, etc.
    - **employment_type**: FULL_TIME, PART_TIME, CONTRACT, INTERN
    - **status**: ACTIVE, ON_LEAVE, TERMINATED
    - **manager_id**: Manager's database ID
    - **search**: Search in name, email, employee_id (case-insensitive)
    """
    from ..schemas.employee_schemas import EmployeeSearchFilter
    
    pagination = PaginationParams(page=page, page_size=page_size)
    filters = EmployeeSearchFilter(
        department=department,
        designation=designation,
        employment_type=employment_type,
        employment_status=status,
        manager_id=manager_id,
        search_query=search
    )
    
    result = await EmployeeController.list_employees(
        filters=filters,
        pagination=pagination
    )
    return success_response(
        data=result.model_dump(),
        message="Employees retrieved successfully"
    )


@router.get(
    "/statistics",
    response_model=dict,
    summary="Get employee statistics",
    description="Get comprehensive employee statistics (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def get_employee_statistics():
    """
    Get employee statistics.
    
    Returns:
    - Total employees
    - Active employees count
    - Breakdown by department
    - Breakdown by employment type
    - New joiners this month
    """
    stats = await EmployeeController.get_employee_statistics()
    return success_response(
        data=stats,
        message="Statistics retrieved successfully"
    )


@router.get(
    "/department/{department}",
    response_model=dict,
    summary="Get employees by department",
    description="Get all employees in a specific department"
)
async def get_employees_by_department(
    department: str,
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):
    """
    Get all employees in a specific department.
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await EmployeeController.get_employees_by_department(department, pagination)
    return success_response(
        data=result.model_dump(),
        message=f"Employees in {department} retrieved successfully"
    )


@router.get(
    "/{employee_id}",
    response_model=dict,
    summary="Get employee by ID",
    description="Get employee details by ID"
)
async def get_employee(
    employee_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get employee by database ID or employee_id.
    
    Returns employee information including manager details.
    """
    employee = await EmployeeController.get_employee(employee_id)
    return success_response(
        data=employee.model_dump(),
        message="Employee retrieved successfully"
    )


@router.put(
    "/{employee_id}",
    response_model=dict,
    summary="Update employee",
    description="Update employee information (Admin/HR only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def update_employee(
    employee_id: str,
    request: EmployeeUpdate
):
    """
    Update employee information.
    
    All fields are optional. Only provided fields will be updated.
    """
    employee = await EmployeeController.update_employee(employee_id, request)
    return success_response(
        data=employee.model_dump(),
        message="Employee updated successfully"
    )


@router.delete(
    "/{employee_id}",
    response_model=dict,
    summary="Delete employee",
    description="Soft delete employee (set status to TERMINATED) (Admin only)",
    dependencies=[Depends(require_admin)]
)
async def delete_employee(employee_id: str):
    """
    Soft delete employee by setting status to TERMINATED.
    
    This preserves the employee record for historical data.
    """
    result = await EmployeeController.delete_employee(employee_id)
    return success_response(
        data=result,
        message="Employee deleted successfully"
    )


@router.get(
    "/manager/{manager_id}/team",
    response_model=dict,
    summary="Get team members",
    description="Get all employees reporting to a manager"
)
async def get_team_members(
    manager_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):
    """
    Get all employees reporting to a specific manager.
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await EmployeeController.get_team_members(manager_id, pagination)
    return success_response(
        data=result.model_dump(),
        message="Team members retrieved successfully"
    )

