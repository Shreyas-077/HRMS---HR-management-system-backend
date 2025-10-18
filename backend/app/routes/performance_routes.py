"""
Performance Routes
Handles performance reviews and goals management
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional
from datetime import datetime

from ..controllers.performance_controller import PerformanceController
from ..schemas.performance_schemas import (
    PerformanceCreate,
    PerformanceUpdate,
    PerformanceResponse,
    PerformanceListResponse,
    PerformanceGoal
)
from ..models.performance import ReviewStatus
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user, require_hr_or_admin
from ..models.user import User
  
from ..utils.responses import success_response

router = APIRouter(prefix="/performance", tags=["Performance"])


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create performance review",
    description="Create a new performance review (Manager/HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def create_review(
    request: PerformanceCreate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Create a new performance review.
    
    - Reviewer ID is automatically set to current user
    - Status starts as DRAFT
    - Prevents duplicate reviews for same period
    """
    review = await PerformanceController.create_review(request, str(current_user.id))
    return success_response(
        data=review.model_dump(),
        message="Performance review created successfully"
    )


@router.put(
    "/{review_id}",
    response_model=dict,
    summary="Update performance review",
    description="Update a performance review"
)
async def update_review(
    review_id: str,
    request: PerformanceUpdate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Update a performance review.
    
    - Cannot update completed reviews
    """
    review = await PerformanceController.update_review(review_id, request, str(current_user.id))
    return success_response(
        data=review.model_dump(),
        message="Performance review updated successfully"
    )


@router.post(
    "/{review_id}/submit",
    response_model=dict,
    summary="Submit performance review",
    description="Submit review for employee acknowledgement"
)
async def submit_review(
    review_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Submit performance review (mark as IN_REVIEW).
    
    - Only reviewer can submit
    - Validates all required ratings are provided
    - Status: DRAFT → IN_REVIEW
    """
    review = await PerformanceController.submit_review(review_id, str(current_user.id))
    return success_response(
        data=review.model_dump(),
        message="Performance review submitted successfully"
    )


@router.post(
    "/{review_id}/acknowledge",
    response_model=dict,
    summary="Acknowledge performance review",
    description="Employee acknowledges review (mark as COMPLETED)"
)
async def acknowledge_review(
    review_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Employee acknowledges performance review (mark as COMPLETED).
    
    - Only the reviewed employee can acknowledge
    - Status: IN_REVIEW → COMPLETED
    """
    review = await PerformanceController.acknowledge_review(review_id, str(current_user.id))
    return success_response(
        data=review.model_dump(),
        message="Performance review acknowledged successfully"
    )


@router.get(
    "/{review_id}",
    response_model=dict,
    summary="Get performance review",
    description="Get performance review by ID"
)
async def get_review(
    review_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get performance review by ID.
    
    Includes employee name.
    """
    review = await PerformanceController.get_review(review_id)
    return success_response(
        data=review.model_dump(),
        message="Performance review retrieved successfully"
    )


@router.get(
    "/employee/{employee_id}",
    response_model=dict,
    summary="Get employee reviews",
    description="Get all performance reviews for an employee"
)
async def get_employee_reviews(
    employee_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):
    """
    Get all performance reviews for an employee.
    
    Returns reviews sorted by period end date (most recent first).
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await PerformanceController.get_employee_reviews(employee_id, pagination)
    return success_response(
        data=result,
        message="Performance reviews retrieved successfully"
    )

@router.get(
    "",
    response_model=dict,
    summary="List performance reviews",
    description="Get paginated list of performance reviews with filters"
)
async def list_reviews(
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[ReviewStatus] = Query(None, description="Filter by review status"),
    reviewer_id: Optional[str] = Query(None, description="Filter by reviewer ID"),
    start_date: Optional[datetime] = Query(None, description="Filter by period start date"),
    end_date: Optional[datetime] = Query(None, description="Filter by period end date")
):
    """
    Get list of performance reviews with filters.
    
    Filters:
    - **status**: DRAFT, IN_REVIEW, COMPLETED
    - **reviewer_id**: Filter by reviewer
    - **start_date**, **end_date**: Filter by review period
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await PerformanceController.list_reviews(
        pagination=pagination,
        status=status,
        reviewer_id=reviewer_id,
        start_date=start_date,
        end_date=end_date
    )
    return success_response(
        data=result,
        message="Performance reviews retrieved successfully"
    )


@router.post(
    "/{review_id}/goals",
    response_model=dict,
    summary="Add goal to review",
    description="Add a goal to a performance review"
)
async def add_goal(
    review_id: str,
    goal: PerformanceGoal,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Add a goal to a performance review.
    
    - Cannot add goals to completed reviews
    """
    review = await PerformanceController.add_goal(review_id, goal)
    return success_response(
        data=review.model_dump(),
        message="Goal added successfully"
    )


@router.delete(
    "/{review_id}",
    response_model=dict,
    summary="Delete performance review",
    description="Delete a performance review (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def delete_review(review_id: str):
    """
    Delete a performance review.
    
    - Cannot delete completed reviews
    """
    result = await PerformanceController.delete_review(review_id)
    return success_response(
        data=result,
        message="Performance review deleted successfully"
    )

