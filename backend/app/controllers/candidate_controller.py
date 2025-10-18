"""
Candidate Controller
Handles business logic for candidate self-service operations
"""

from datetime import datetime
from typing import List, Optional

from beanie import PydanticObjectId
from beanie.operators import And, In
from loguru import logger

from ..models.candidate import Candidate
from ..models.application import Application, ApplicationStatus
from ..models.interview import Interview, InterviewStatus
from ..models.job import Job, JobStatus
from ..models.resume import Resume
from ..schemas.candidate_schemas import (
    CandidateCreate,
    CandidateUpdate,
    CandidateResponse
)
from ..schemas.application_schemas import ApplicationCreate, ApplicationResponse, ApplicationListResponse
from ..schemas.interview_schemas import InterviewResponse
from ..schemas.job_schemas import JobResponse, JobListResponse
from ..schemas.common_schemas import PaginationParams, PaginationMeta
from ..utils.exceptions import NotFoundException, ConflictException, BadRequestException


class CandidateController:
    """Controller for candidate operations"""
    
    @staticmethod
    async def register_candidate(request: CandidateCreate) -> CandidateResponse:
        """Register a new candidate"""
        try:
            # Check if email already exists
            existing = await Candidate.find_one(Candidate.email == request.email)
            if existing:
                raise ConflictException(f"Candidate with email {request.email} already exists")
            
            # Check if phone already exists
            if request.phone:
                existing_phone = await Candidate.find_one(Candidate.phone == request.phone)
                if existing_phone:
                    raise ConflictException(f"Candidate with phone {request.phone} already exists")
            
            # Create candidate
            candidate_data = request.model_dump()
            candidate = Candidate(**candidate_data)
            await candidate.insert()
            
            logger.info(f"Candidate registered: {candidate.email}")
            
            # Convert to response using model_validate for proper date handling
            return CandidateResponse.model_validate(candidate)
            
        except ConflictException:
            raise
        except Exception as e:
            logger.error(f"Error registering candidate: {str(e)}")
            raise BadRequestException(f"Failed to register candidate: {str(e)}")
    
    @staticmethod
    async def get_candidate(candidate_id: str) -> CandidateResponse:
        """Get candidate by ID"""
        try:
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Convert to response using model_validate for proper date handling
            return CandidateResponse.model_validate(candidate)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching candidate: {str(e)}")
            raise BadRequestException(f"Failed to fetch candidate: {str(e)}")
    
    @staticmethod
    async def update_candidate(candidate_id: str, request: CandidateUpdate) -> CandidateResponse:
        """Update candidate profile"""
        try:
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Check email uniqueness if being updated
            update_data = request.model_dump(exclude_unset=True)
            
            if "email" in update_data and update_data["email"] != candidate.email:
                existing = await Candidate.find_one(Candidate.email == update_data["email"])
                if existing:
                    raise ConflictException(f"Email {update_data['email']} is already in use")
            
            # Check phone uniqueness if being updated
            if "phone" in update_data and update_data["phone"] != candidate.phone:
                existing_phone = await Candidate.find_one(Candidate.phone == update_data["phone"])
                if existing_phone:
                    raise ConflictException(f"Phone {update_data['phone']} is already in use")
            
            # Update fields
            for field, value in update_data.items():
                setattr(candidate, field, value)
            
            candidate.updated_at = datetime.utcnow()
            await candidate.save()
            
            logger.info(f"Candidate {candidate.email} profile updated")
            
            # Convert to response using model_validate for proper date handling
            return CandidateResponse.model_validate(candidate)
            
        except (NotFoundException, ConflictException):
            raise
        except Exception as e:
            logger.error(f"Error updating candidate: {str(e)}")
            raise BadRequestException(f"Failed to update candidate: {str(e)}")
    
    @staticmethod
    async def get_candidate_profile(candidate_id: str) -> CandidateResponse:
        """Get complete candidate profile with applications and interviews"""
        try:
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Get all applications
            applications = await Application.find(
                Application.candidate_id == PydanticObjectId(candidate_id)
            ).sort(-Application.applied_date).to_list()
            
            # Get application details with job info
            application_list = []
            for app in applications:
                job = await Job.get(app.job_id)
                app_data = app.model_dump()
                app_data["id"] = str(app.id)
                app_data["candidate_id"] = str(app.candidate_id)
                app_data["job_id"] = str(app.job_id)
                app_data["job_title"] = job.job_title if job else "Unknown"
                application_list.append(app_data)
            
            # Get all interviews for these applications
            application_ids = [app.id for app in applications]
            interviews = await Interview.find(
                In(Interview.application_id, application_ids)
            ).sort(Interview.scheduled_date).to_list()
            
            # Get interview details
            interview_list = []
            for interview in interviews:
                interview_data = interview.model_dump()
                interview_data["id"] = str(interview.id)
                interview_data["application_id"] = str(interview.application_id)
                interview_data["interviewer_ids"] = [str(id) for id in interview.interviewer_ids]
                
                # Get job title from application
                app = next((a for a in applications if a.id == interview.application_id), None)
                if app:
                    job = await Job.get(app.job_id)
                    interview_data["job_title"] = job.job_title if job else "Unknown"
                
                interview_list.append(interview_data)
            
            # Get resume count
            resume_count = await Resume.find(
                Resume.candidate_id == PydanticObjectId(candidate_id)
            ).count()
            
            # Calculate profile completion percentage
            profile_fields = [
                candidate.first_name,
                candidate.last_name,
                candidate.email,
                candidate.phone,
                candidate.current_location,
                candidate.linkedin_url,
                candidate.skills,
                candidate.total_experience_years
            ]
            
            filled_fields = sum([1 for field in profile_fields if field])
            profile_completion = (filled_fields / len(profile_fields)) * 100
            
            logger.info(f"Retrieved profile for candidate {candidate.email}")
            
            # Build profile response using model_validate for proper date handling
            return CandidateResponse.model_validate(candidate)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching candidate profile: {str(e)}")
            raise BadRequestException(f"Failed to fetch candidate profile: {str(e)}")
    
    @staticmethod
    async def apply_for_job(
        candidate_id: str,
        request: ApplicationCreate
    ) -> ApplicationResponse:
        """Submit job application"""
        try:
            # Verify candidate exists
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Verify job exists and is open
            job = await Job.get(request.job_id)
            if not job:
                raise NotFoundException(f"Job not found with ID: {request.job_id}")
            
            if job.status != JobStatus.OPEN:
                raise BadRequestException(f"Job is not accepting applications (status: {job.status.value})")
            
            # Check if already applied
            existing = await Application.find_one(
                And(
                    Application.candidate_id == PydanticObjectId(candidate_id),
                    Application.job_id == PydanticObjectId(request.job_id)
                )
            )
            
            if existing:
                raise ConflictException("You have already applied for this job")
            
            # Verify resume exists if provided
            if request.resume_id:
                resume = await Resume.get(request.resume_id)
                if not resume or str(resume.candidate_id) != candidate_id:
                    raise NotFoundException("Resume not found or doesn't belong to you")
            
            # Create application
            application_data = request.model_dump()
            application_data["candidate_id"] = PydanticObjectId(candidate_id)
            application_data["job_id"] = PydanticObjectId(request.job_id)
            if request.resume_id:
                application_data["resume_id"] = PydanticObjectId(request.resume_id)
            
            application = Application(**application_data)
            await application.insert()
            
            logger.info(f"Candidate {candidate.email} applied for job {job.job_title}")
            
            # Convert to response
            response_data = application.model_dump()
            response_data["id"] = str(application.id)
            response_data["candidate_id"] = str(application.candidate_id)
            response_data["job_id"] = str(application.job_id)
            if application.resume_id:
                response_data["resume_id"] = str(application.resume_id)
            response_data["candidate_name"] = f"{candidate.first_name} {candidate.last_name}"
            response_data["job_title"] = job.job_title
            
            return ApplicationResponse(**response_data)
            
        except (NotFoundException, ConflictException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error submitting application: {str(e)}")
            raise BadRequestException(f"Failed to submit application: {str(e)}")
    
    @staticmethod
    async def get_my_applications(
        candidate_id: str,
        pagination: PaginationParams,
        status: Optional[ApplicationStatus] = None
    ) -> ApplicationListResponse:
        """Get all applications for a candidate"""
        try:
            # Verify candidate exists
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Build query filters
            filters = [Application.candidate_id == PydanticObjectId(candidate_id)]
            
            if status:
                filters.append(Application.status == status)
            
            # Build query
            query = Application.find(And(*filters))
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            applications = await query.sort(-Application.applied_date).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to response with job details
            application_responses = []
            candidate_name = f"{candidate.first_name} {candidate.last_name}"
            
            for app in applications:
                job = await Job.get(app.job_id)
                
                response_data = app.model_dump()
                response_data["id"] = str(app.id)
                response_data["candidate_id"] = str(app.candidate_id)
                response_data["job_id"] = str(app.job_id)
                if app.resume_id:
                    response_data["resume_id"] = str(app.resume_id)
                response_data["candidate_name"] = candidate_name
                response_data["job_title"] = job.job_title if job else "Unknown"
                application_responses.append(ApplicationResponse(**response_data))
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(application_responses)} applications for candidate {candidate.email}")
            
            return ApplicationListResponse(
                applications=application_responses,
                pagination=pagination_meta
            )
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching applications: {str(e)}")
            raise BadRequestException(f"Failed to fetch applications: {str(e)}")
    
    @staticmethod
    async def get_my_interviews(candidate_id: str) -> List[InterviewResponse]:
        """Get all scheduled interviews for a candidate"""
        try:
            # Verify candidate exists
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Get all applications for candidate
            applications = await Application.find(
                Application.candidate_id == PydanticObjectId(candidate_id)
            ).to_list()
            
            if not applications:
                return []
            
            application_ids = [app.id for app in applications]
            
            # Get all interviews for these applications
            interviews = await Interview.find(
                And(
                    In(Interview.application_id, application_ids),
                    Interview.status != InterviewStatus.CANCELLED
                )
            ).sort(Interview.scheduled_date).to_list()
            
            # Convert to response with job details
            interview_responses = []
            candidate_name = f"{candidate.first_name} {candidate.last_name}"
            
            for interview in interviews:
                # Get application and job details
                app = next((a for a in applications if a.id == interview.application_id), None)
                job = await Job.get(app.job_id) if app else None
                
                response_data = interview.model_dump()
                response_data["id"] = str(interview.id)
                response_data["application_id"] = str(interview.application_id)
                response_data["interviewer_ids"] = [str(id) for id in interview.interviewer_ids]
                response_data["candidate_name"] = candidate_name
                response_data["job_title"] = job.job_title if job else "Unknown"
                interview_responses.append(InterviewResponse(**response_data))
            
            logger.info(f"Retrieved {len(interview_responses)} interviews for candidate {candidate.email}")
            
            return interview_responses
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching interviews: {str(e)}")
            raise BadRequestException(f"Failed to fetch interviews: {str(e)}")
    
    @staticmethod
    async def get_available_jobs(
        pagination: PaginationParams,
        department: Optional[str] = None,
        location: Optional[str] = None,
        min_experience: Optional[int] = None,
        max_experience: Optional[int] = None
    ) -> JobListResponse:
        """Get all open job postings available for application"""
        try:
            # Build query filters - only show OPEN jobs
            filters = [Job.status == JobStatus.OPEN]
            
            if department:
                filters.append(Job.department == department)
            
            if location:
                from beanie.operators import RegEx
                filters.append(RegEx(Job.location, location, "i"))
            
            if min_experience is not None:
                from beanie.operators import GTE
                filters.append(GTE(Job.min_experience_years, min_experience))
            
            if max_experience is not None:
                from beanie.operators import LTE
                filters.append(LTE(Job.max_experience_years, max_experience))
            
            # Build query
            query = Job.find(And(*filters))
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting (newest first)
            jobs = await query.sort(-Job.posted_date).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to response
            job_responses = []
            for job in jobs:
                response_data = job.model_dump()
                response_data["id"] = str(job.id)
                if job.hiring_manager:
                    response_data["hiring_manager"] = str(job.hiring_manager)
                job_responses.append(JobResponse(**response_data))
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(job_responses)} available jobs")
            
            return JobListResponse(
                jobs=job_responses,
                pagination=pagination_meta
            )
            
        except Exception as e:
            logger.error(f"Error fetching available jobs: {str(e)}")
            raise BadRequestException(f"Failed to fetch available jobs: {str(e)}")
    
    @staticmethod
    async def withdraw_application(candidate_id: str, application_id: str) -> dict:
        """Withdraw a job application"""
        try:
            # Get application
            application = await Application.get(application_id)
            if not application:
                raise NotFoundException(f"Application not found with ID: {application_id}")
            
            # Verify ownership
            if str(application.candidate_id) != candidate_id:
                raise BadRequestException("You can only withdraw your own applications")
            
            # Check if can be withdrawn
            if application.status in [ApplicationStatus.ACCEPTED, ApplicationStatus.REJECTED]:
                raise BadRequestException(f"Cannot withdraw {application.status.value} applications")
            
            # Update status to withdrawn
            application.status = ApplicationStatus.WITHDRAWN
            application.updated_at = datetime.utcnow()
            await application.save()
            
            logger.info(f"Application {application_id} withdrawn by candidate {candidate_id}")
            
            return {"message": "Application withdrawn successfully"}
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error withdrawing application: {str(e)}")
            raise BadRequestException(f"Failed to withdraw application: {str(e)}")

