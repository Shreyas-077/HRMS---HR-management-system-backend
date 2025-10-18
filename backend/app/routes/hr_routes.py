"""
HR Routes
Handles recruitment operations (jobs, applications, interviews)
"""

from fastapi import APIRouter, Depends, Query, status
from typing import Annotated, Optional

from ..controllers.hr_controller import HRController
from ..schemas.job_schemas import JobCreate, JobUpdate, JobResponse, JobListResponse
from ..schemas.application_schemas import (
    ApplicationResponse,
    ApplicationListResponse,
    ApplicationUpdate
)
from ..schemas.interview_schemas import (
    InterviewCreate,
    InterviewUpdate,
    InterviewResponse,
    InterviewListResponse
)
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user, require_hr_or_admin
from ..models.user import User
from ..models.job import JobStatus
from ..models.application import ApplicationStatus
from ..models.interview import InterviewStatus
from ..utils.responses import success_response

router = APIRouter(prefix="/hr", tags=["HR & Recruitment"])


# ===== Job Management Routes =====

@router.post(
    "/jobs",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create job posting",
    description="Create a new job posting (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def create_job(
    request: JobCreate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Create a new job posting.
    
    Required fields:
    - **job_code**: Unique job identifier
    - **title**: Job title
    - **department**: Department name
    - **location**: Job location
    - **description**: Detailed job description
    """
    job = await HRController.create_job(request, str(current_user.id))
    return success_response(
        data=job.model_dump(),
        message="Job posting created successfully"
    )


@router.put(
    "/jobs/{job_id}",
    response_model=dict,
    summary="Update job posting",
    description="Update a job posting (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def update_job(
    job_id: str,
    request: JobUpdate
):
    """
    Update a job posting.
    
    All fields are optional. Only provided fields will be updated.
    """
    job = await HRController.update_job(job_id, request)
    return success_response(
        data=job.model_dump(),
        message="Job posting updated successfully"
    )


@router.get(
    "/jobs/{job_id}",
    response_model=dict,
    summary="Get job posting",
    description="Get job posting by ID"
)
async def get_job(
    job_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get job posting by ID.
    """
    job = await HRController.get_job(job_id)
    return success_response(
        data=job.model_dump(),
        message="Job posting retrieved successfully"
    )


@router.get(
    "/jobs",
    response_model=dict,
    summary="List job postings",
    description="Get paginated list of job postings with filters"
)
async def list_jobs(
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[JobStatus] = Query(None, description="Filter by status"),
    department: Optional[str] = Query(None, description="Filter by department"),
    location: Optional[str] = Query(None, description="Filter by location"),
    search: Optional[str] = Query(None, description="Search in title and description")
):
    """
    Get list of job postings with filters.
    
    Filters:
    - **status**: OPEN, CLOSED, ON_HOLD
    - **department**: Engineering, HR, Finance, etc.
    - **location**: Office location
    - **search**: Search in job title and description
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await HRController.list_jobs(
        pagination=pagination,
        status=status,
        department=department,
        location=location,
        search=search
    )
    return success_response(
        data=result.model_dump(),
        message="Job postings retrieved successfully"
    )


@router.post(
    "/jobs/{job_id}/close",
    response_model=dict,
    summary="Close job posting",
    description="Close a job posting (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def close_job(job_id: str):
    """
    Close a job posting.
    
    Status changes to CLOSED.
    """
    job = await HRController.close_job(job_id)
    return success_response(
        data=job.model_dump(),
        message="Job posting closed successfully"
    )


# ===== Application Management Routes =====

@router.get(
    "/applications/{application_id}",
    response_model=dict,
    summary="Get application",
    description="Get application by ID (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def get_application(application_id: str):
    """
    Get application by ID.
    
    Includes candidate and job details.
    """
    application = await HRController.get_application(application_id)
    return success_response(
        data=application.model_dump(),
        message="Application retrieved successfully"
    )


@router.get(
    "/applications",
    response_model=dict,
    summary="List applications",
    description="Get paginated list of applications with filters (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def list_applications(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    job_id: Optional[str] = Query(None, description="Filter by job ID"),
    status: Optional[ApplicationStatus] = Query(None, description="Filter by status"),
    candidate_id: Optional[str] = Query(None, description="Filter by candidate ID")
):
    """
    Get list of applications with filters.
    
    Filters:
    - **job_id**: Filter by specific job
    - **status**: PENDING, SHORTLISTED, REJECTED, ACCEPTED, WITHDRAWN
    - **candidate_id**: Filter by specific candidate
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await HRController.list_applications(
        pagination=pagination,
        job_id=job_id,
        status=status,
        candidate_id=candidate_id
    )
    return success_response(
        data=result.model_dump(),
        message="Applications retrieved successfully"
    )


@router.put(
    "/applications/{application_id}/status",
    response_model=dict,
    summary="Update application status",
    description="Update application status - shortlist, reject, etc. (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def update_application_status(
    application_id: str,
    request: ApplicationUpdate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Update application status.
    
    Status options:
    - SHORTLISTED: Move to next round
    - REJECTED: Reject application
    - ACCEPTED: Offer extended
    """
    application = await HRController.update_application_status(
        application_id, request, str(current_user.id)
    )
    return success_response(
        data=application.model_dump(),
        message="Application status updated successfully"
    )


# ===== Interview Management Routes =====

@router.post(
    "/interviews",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule interview",
    description="Schedule a new interview (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def schedule_interview(
    request: InterviewCreate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Schedule a new interview.
    
    Required fields:
    - **application_id**: Application to interview
    - **interview_type**: PHONE, VIDEO, IN_PERSON, TECHNICAL, HR
    - **scheduled_date**: Interview date and time
    - **interviewer_ids**: List of interviewer employee IDs
    """
    interview = await HRController.schedule_interview(request, str(current_user.id))
    return success_response(
        data=interview.model_dump(),
        message="Interview scheduled successfully"
    )


@router.put(
    "/interviews/{interview_id}",
    response_model=dict,
    summary="Update interview",
    description="Update interview details (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def update_interview(
    interview_id: str,
    request: InterviewUpdate
):
    """
    Update interview details.
    
    - Cannot update completed or cancelled interviews
    """
    interview = await HRController.update_interview(interview_id, request)
    return success_response(
        data=interview.model_dump(),
        message="Interview updated successfully"
    )


@router.post(
    "/interviews/{interview_id}/cancel",
    response_model=dict,
    summary="Cancel interview",
    description="Cancel an interview (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def cancel_interview(
    interview_id: str,
    reason: str = Query(..., description="Cancellation reason")
):
    """
    Cancel an interview.
    
    - Cannot cancel completed interviews
    - Requires cancellation reason
    """
    interview = await HRController.cancel_interview(interview_id, reason)
    return success_response(
        data=interview.model_dump(),
        message="Interview cancelled successfully"
    )


@router.get(
    "/interviews/{interview_id}",
    response_model=dict,
    summary="Get interview",
    description="Get interview by ID (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def get_interview(interview_id: str):
    """
    Get interview by ID.
    
    Includes candidate and job details.
    """
    interview = await HRController.get_interview(interview_id)
    return success_response(
        data=interview.model_dump(),
        message="Interview retrieved successfully"
    )


@router.get(
    "/interviews",
    response_model=dict,
    summary="List interviews",
    description="Get paginated list of interviews with filters (HR/Admin only)",
    dependencies=[Depends(require_hr_or_admin)]
)
async def list_interviews(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    application_id: Optional[str] = Query(None, description="Filter by application ID"),
    interviewer_id: Optional[str] = Query(None, description="Filter by interviewer ID"),
    status: Optional[InterviewStatus] = Query(None, description="Filter by status")
):
    """
    Get list of interviews with filters.
    
    Filters:
    - **application_id**: Filter by specific application
    - **interviewer_id**: Filter by specific interviewer
    - **status**: SCHEDULED, COMPLETED, CANCELLED, RESCHEDULED
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await HRController.list_interviews(
        pagination=pagination,
        application_id=application_id,
        interviewer_id=interviewer_id,
        status=status
    )
    return success_response(
        data=result.model_dump(),
        message="Interviews retrieved successfully"
    )
