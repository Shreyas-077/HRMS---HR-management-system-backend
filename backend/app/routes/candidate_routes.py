"""
Candidate Routes
Handles candidate self-service operations
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional

from ..controllers.candidate_controller import CandidateController
from ..schemas.candidate_schemas import (
    CandidateCreate,
    CandidateUpdate,
    CandidateResponse
)
from ..schemas.application_schemas import ApplicationCreate, ApplicationResponse, ApplicationListResponse
from ..schemas.interview_schemas import InterviewResponse
from ..schemas.job_schemas import JobListResponse
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user
from ..models.user import User
from ..models.application import ApplicationStatus
from ..utils.responses import success_response

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Register as candidate",
    description="Register a new candidate account"
)
async def register_candidate(request: CandidateCreate):
    """
    Register a new candidate.
    
    Required fields:
    - **first_name**, **last_name**: Candidate name
    - **email**: Unique email address
    - **phone**: Contact number
    """
    candidate = await CandidateController.register_candidate(request)
    return success_response(
        data=candidate.model_dump(),
        message="Candidate registered successfully"
    )


@router.get(
    "/me",
    response_model=dict,
    summary="Get current candidate",
    description="Get authenticated candidate information"
)
async def get_current_candidate(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get current authenticated candidate information.
    """
    candidate = await CandidateController.get_candidate(str(current_user.id))
    return success_response(
        data=candidate.model_dump(),
        message="Candidate information retrieved successfully"
    )


@router.put(
    "/me",
    response_model=dict,
    summary="Update candidate profile",
    description="Update authenticated candidate profile"
)
async def update_profile(
    request: CandidateUpdate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Update current candidate profile.
    
    All fields are optional. Only provided fields will be updated.
    """
    candidate = await CandidateController.update_candidate(str(current_user.id), request)
    return success_response(
        data=candidate.model_dump(),
        message="Profile updated successfully"
    )


@router.get(
    "/me/profile",
    response_model=dict,
    summary="Get complete candidate profile",
    description="Get complete profile with applications and interviews"
)
async def get_candidate_profile(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get complete candidate profile.
    
    Includes:
    - Candidate information
    - All applications with job details
    - All interviews with job details
    - Resume count
    - Profile completion percentage
    """
    profile = await CandidateController.get_candidate_profile(str(current_user.id))
    return success_response(
        data=profile.model_dump(),
        message="Profile retrieved successfully"
    )


@router.post(
    "/applications",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Apply for job",
    description="Submit a job application"
)
async def apply_for_job(
    request: ApplicationCreate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Submit a job application.
    
    Required fields:
    - **job_id**: Job to apply for (must be OPEN)
    - **resume_id**: Resume to submit (optional)
    - **cover_letter**: Cover letter text (optional)
    
    - Prevents duplicate applications
    - Verifies job is accepting applications
    """
    application = await CandidateController.apply_for_job(
        candidate_id=str(current_user.id),
        request=request
    )
    return success_response(
        data=application.model_dump(),
        message="Application submitted successfully"
    )


@router.get(
    "/applications",
    response_model=dict,
    summary="Get my applications",
    description="Get all applications for current candidate"
)
async def get_my_applications(
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[ApplicationStatus] = Query(None, description="Filter by status")
):
    """
    Get all applications for current candidate.
    
    Returns applications sorted by applied date (most recent first).
    
    Filter by status: PENDING, SHORTLISTED, REJECTED, ACCEPTED, WITHDRAWN
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await CandidateController.get_my_applications(
        candidate_id=str(current_user.id),
        pagination=pagination,
        status=status
    )
    return success_response(
        data=result.model_dump(),
        message="Applications retrieved successfully"
    )


@router.delete(
    "/applications/{application_id}",
    response_model=dict,
    summary="Withdraw application",
    description="Withdraw a job application"
)
async def withdraw_application(
    application_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Withdraw a job application.
    
    - Can only withdraw own applications
    - Cannot withdraw accepted or rejected applications
    """
    result = await CandidateController.withdraw_application(
        candidate_id=str(current_user.id),
        application_id=application_id
    )
    return success_response(
        data=result,
        message="Application withdrawn successfully"
    )


@router.get(
    "/interviews",
    response_model=dict,
    summary="Get my interviews",
    description="Get all scheduled interviews for current candidate"
)
async def get_my_interviews(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get all scheduled interviews for current candidate.
    
    Excludes cancelled interviews.
    Returns interviews sorted by scheduled date.
    """
    interviews = await CandidateController.get_my_interviews(str(current_user.id))
    return success_response(
        data=[interview.model_dump() for interview in interviews],
        message="Interviews retrieved successfully"
    )


@router.get(
    "/jobs",
    response_model=dict,
    summary="Get available jobs",
    description="Get all open job postings available for application"
)
async def get_available_jobs(
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    department: Optional[str] = Query(None, description="Filter by department"),
    location: Optional[str] = Query(None, description="Filter by location"),
    min_experience: Optional[int] = Query(None, ge=0, description="Minimum experience years"),
    max_experience: Optional[int] = Query(None, ge=0, description="Maximum experience years")
):
    """
    Get all open job postings.
    
    Filters:
    - **department**: Engineering, HR, Finance, etc.
    - **location**: Office location
    - **min_experience**: Minimum years of experience
    - **max_experience**: Maximum years of experience
    
    Returns only OPEN jobs sorted by posted date (newest first).
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await CandidateController.get_available_jobs(
        pagination=pagination,
        department=department,
        location=location,
        min_experience=min_experience,
        max_experience=max_experience
    )
    return success_response(
        data=result.model_dump(),
        message="Available jobs retrieved successfully"
    )
