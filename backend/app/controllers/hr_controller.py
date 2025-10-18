"""
HR Controller
Handles business logic for job postings, applications, interviews, and offers
"""

from datetime import datetime
from typing import List, Optional
from decimal import Decimal

from beanie import PydanticObjectId
from beanie.operators import And, In, RegEx
from loguru import logger

from ..models.job import Job, JobStatus
from ..models.application import Application, ApplicationStatus
from ..models.interview import Interview, InterviewStatus
from ..models.candidate import Candidate
from ..models.employee import Employee
from ..schemas.job_schemas import (
    JobCreate,
    JobUpdate,
    JobResponse,
    JobListResponse,
    JobListItem
)
from ..schemas.application_schemas import (
    ApplicationResponse,
    ApplicationListResponse,
    ApplicationUpdate
)
from ..schemas.interview_schemas import (
    InterviewCreate,
    InterviewUpdate,
    InterviewResponse,
    InterviewListResponse,
    InterviewRescheduleRequest
)
from ..schemas.common_schemas import PaginationParams, PaginationMeta
from ..utils.exceptions import NotFoundException, ConflictException, BadRequestException


class HRController:
    """Controller for HR recruitment operations"""
    
    @staticmethod
    def _build_job_response(job: Job) -> JobResponse:
        """Helper to build JobResponse from Job model"""
        return JobResponse(
            id=str(job.id),
            title=job.job_title,
            department=job.department,
            location=job.location,
            job_type=job.job_type,
            experience_level=job.experience_level,
            status=job.status,
            description=job.job_description,
            requirements=job.qualifications,
            responsibilities=job.responsibilities if hasattr(job, 'responsibilities') else [],
            required_skills=job.required_skills,
            preferred_skills=job.optional_skills,
            min_experience_years=job.min_experience,
            max_experience_years=job.max_experience,
            min_salary=Decimal(str(job.min_salary)) if job.min_salary else None,
            max_salary=Decimal(str(job.max_salary)) if job.max_salary else None,
            number_of_positions=job.number_of_openings,
            deadline=job.application_deadline,
            benefits=job.benefits,
            total_applications=job.total_applications,
            shortlisted_applications=job.shortlisted_applications,
            rejected_applications=job.rejected_applications,
            pending_applications=0,  # Calculate if needed
            ai_screening_enabled=job.ai_screening_enabled,
            ai_screening_threshold=Decimal(str(job.ai_screening_threshold)) if job.ai_screening_threshold else None,
            ai_screening_keywords=job.required_keywords,
            posted_by=job.posted_by_id,
            posted_by_name=job.posted_by_name,
            posted_at=job.created_at,
            created_at=job.created_at
        )
    
    @staticmethod
    def _build_job_list_item(job: Job) -> JobListItem:
        """Helper to build JobListItem from Job model"""
        return JobListItem(
            id=str(job.id),
            title=job.job_title,
            department=job.department,
            location=job.location,
            job_type=job.job_type,
            experience_level=job.experience_level,
            status=job.status,
            number_of_positions=job.number_of_openings,
            total_applications=job.total_applications,
            deadline=job.application_deadline,
            posted_at=job.created_at
        )
    
    # ===== Job Management =====
    
    @staticmethod
    async def create_job(request: JobCreate, created_by: str) -> JobResponse:
        """Create a new job posting"""
        try:
            # Generate unique job code
            from datetime import datetime
            timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
            job_count = await Job.count() + 1
            job_code = f"JOB-{timestamp}-{job_count:04d}"
            
            # Verify hiring manager exists if provided
            hiring_manager_id = None
            if hasattr(request, 'hiring_manager') and request.hiring_manager:
                manager = await Employee.get(request.hiring_manager)
                if not manager:
                    raise NotFoundException(f"Hiring manager not found with ID: {request.hiring_manager}")
                hiring_manager_id = PydanticObjectId(request.hiring_manager)
            
            # Create job data
            job_data = request.model_dump()
            job_data["job_code"] = job_code
            job_data["job_title"] = request.title
            job_data["job_description"] = request.description
            job_data["required_skills"] = request.required_skills
            job_data["optional_skills"] = request.preferred_skills or []
            job_data["min_experience"] = request.min_experience_years
            job_data["max_experience"] = request.max_experience_years or request.min_experience_years
            job_data["number_of_openings"] = request.number_of_positions
            job_data["application_deadline"] = request.deadline
            job_data["posted_by_id"] = created_by
            job_data["posted_by_name"] = "HR User"  # TODO: Get from user
            
            # Convert Decimal to float for salary and threshold fields
            if job_data.get("min_salary") is not None:
                job_data["min_salary"] = float(job_data["min_salary"])
            if job_data.get("max_salary") is not None:
                job_data["max_salary"] = float(job_data["max_salary"])
            if job_data.get("ai_screening_threshold") is not None:
                job_data["ai_screening_threshold"] = float(job_data["ai_screening_threshold"])
            
            if hiring_manager_id:
                job_data["hiring_manager_id"] = str(hiring_manager_id)
            
            # Remove schema-only fields
            job_data.pop("title", None)
            job_data.pop("description", None)
            job_data.pop("preferred_skills", None)
            job_data.pop("min_experience_years", None)
            job_data.pop("max_experience_years", None)
            job_data.pop("number_of_positions", None)
            job_data.pop("deadline", None)
            job_data.pop("ai_screening_keywords", None)
            
            job = Job(**job_data)
            await job.insert()
            
            logger.info(f"Job posting created: {job.job_code} by user {created_by}")
            
            # Convert to response using helper for proper field mapping
            return HRController._build_job_response(job)
            
        except (NotFoundException, ConflictException):
            raise
        except Exception as e:
            logger.error(f"Error creating job: {str(e)}")
            raise BadRequestException(f"Failed to create job: {str(e)}")
    
    @staticmethod
    async def update_job(job_id: str, request: JobUpdate) -> JobResponse:
        """Update a job posting"""
        try:
            job = await Job.get(job_id)
            if not job:
                raise NotFoundException(f"Job not found with ID: {job_id}")
            
            # Update fields with proper field mapping (schema → model)
            update_data = request.model_dump(exclude_unset=True)
            
            # Map schema fields to model fields
            field_mapping = {
                "title": "job_title",
                "description": "job_description",
                "requirements": "qualifications",
                "preferred_skills": "optional_skills",
                "min_experience_years": "min_experience",
                "max_experience_years": "max_experience",
                "number_of_positions": "number_of_openings",
                "deadline": "application_deadline",
                "ai_screening_keywords": "required_keywords"
            }
            
            # Apply field mappings
            for schema_field, model_field in field_mapping.items():
                if schema_field in update_data:
                    update_data[model_field] = update_data.pop(schema_field)
            
            # Convert Decimal to float for salary and threshold fields
            decimal_fields = ["min_salary", "max_salary", "ai_screening_threshold"]
            for field in decimal_fields:
                if field in update_data and update_data[field] is not None:
                    update_data[field] = float(update_data[field])
            
            # Verify hiring manager if being updated
            if "hiring_manager" in update_data and update_data["hiring_manager"]:
                manager = await Employee.get(update_data["hiring_manager"])
                if not manager:
                    raise NotFoundException(f"Hiring manager not found with ID: {update_data['hiring_manager']}")
                update_data["hiring_manager_id"] = str(update_data.pop("hiring_manager"))
                update_data["hiring_manager_name"] = f"{manager.first_name} {manager.last_name}"
            
            # Update job fields
            for field, value in update_data.items():
                if hasattr(job, field):
                    setattr(job, field, value)
            
            job.updated_at = datetime.utcnow()
            await job.save()
            
            logger.info(f"Job {job.job_code} updated")
            
            # Convert to response using helper for proper field mapping
            return HRController._build_job_response(job)
            
        except (NotFoundException, ConflictException):
            raise
        except Exception as e:
            logger.error(f"Error updating job: {str(e)}")
            raise BadRequestException(f"Failed to update job: {str(e)}")
    
    @staticmethod
    async def get_job(job_id: str) -> JobResponse:
        """Get job by ID"""
        try:
            job = await Job.get(job_id)
            if not job:
                raise NotFoundException(f"Job not found with ID: {job_id}")
            
            # Convert to response using model_validate for proper date handling
            return HRController._build_job_response(job)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching job: {str(e)}")
            raise BadRequestException(f"Failed to fetch job: {str(e)}")
    
    @staticmethod
    async def list_jobs(
        pagination: PaginationParams,
        status: Optional[JobStatus] = None,
        department: Optional[str] = None,
        location: Optional[str] = None,
        search: Optional[str] = None
    ) -> JobListResponse:
        """List jobs with filters"""
        try:
            # Build query filters
            filters = []
            
            if status:
                filters.append(Job.status == status)
            
            if department:
                filters.append(Job.department == department)
            
            if location:
                filters.append(RegEx(Job.location, location, "i"))
            
            if search:
                # Search in title and description
                filters.append(
                    RegEx(Job.job_title, search, "i")
                )
            
            # Build query
            if filters:
                query = Job.find(And(*filters))
            else:
                query = Job.find()
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            jobs = await query.sort(-Job.created_at).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to list items
            job_list_items = [HRController._build_job_list_item(job) for job in jobs]
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(job_list_items)} jobs")
            
            return JobListResponse(
                jobs=job_list_items,
                pagination=pagination_meta
            )
            
        except Exception as e:
            logger.error(f"Error listing jobs: {str(e)}")
            raise BadRequestException(f"Failed to list jobs: {str(e)}")
    
    @staticmethod
    async def close_job(job_id: str) -> JobResponse:
        """Close a job posting"""
        try:
            job = await Job.get(job_id)
            if not job:
                raise NotFoundException(f"Job not found with ID: {job_id}")
            
            job.status = JobStatus.CLOSED
            job.updated_at = datetime.utcnow()
            await job.save()
            
            logger.info(f"Job {job.job_code} closed")
            
            # Convert to response using model_validate for proper date handling
            return HRController._build_job_response(job)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error closing job: {str(e)}")
            raise BadRequestException(f"Failed to close job: {str(e)}")
    
    # ===== Application Management =====
    
    @staticmethod
    async def get_application(application_id: str) -> ApplicationResponse:
        """Get application by ID"""
        try:
            application = await Application.get(application_id)
            if not application:
                raise NotFoundException(f"Application not found with ID: {application_id}")
            
            # Get candidate and job details
            candidate = await Candidate.get(application.candidate_id)
            job = await Job.get(application.job_id)
            
            # Convert to response using model_validate for proper date handling
            response = ApplicationResponse.model_validate(application)
            # Override with formatted names
            if candidate:
                response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
            if job:
                response.job_title = job.job_title
            
            return response
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching application: {str(e)}")
            raise BadRequestException(f"Failed to fetch application: {str(e)}")
    
    @staticmethod
    async def list_applications(
        pagination: PaginationParams,
        job_id: Optional[str] = None,
        status: Optional[ApplicationStatus] = None,
        candidate_id: Optional[str] = None
    ) -> ApplicationListResponse:
        """List applications with filters"""
        try:
            # Build query filters
            filters = []
            
            if job_id:
                filters.append(Application.job_id == PydanticObjectId(job_id))
            
            if status:
                filters.append(Application.status == status)
            
            if candidate_id:
                filters.append(Application.candidate_id == PydanticObjectId(candidate_id))
            
            # Build query
            if filters:
                query = Application.find(And(*filters))
            else:
                query = Application.find()
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            applications = await query.sort(-Application.applied_date).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to response with candidate and job details using model_validate
            application_responses = []
            for app in applications:
                candidate = await Candidate.get(app.candidate_id)
                job = await Job.get(app.job_id)
                
                response = ApplicationResponse.model_validate(app)
                # Override with formatted names
                if candidate:
                    response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
                if job:
                    response.job_title = job.job_title
                application_responses.append(response)
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(application_responses)} applications")
            
            return ApplicationListResponse(
                applications=application_responses,
                pagination=pagination_meta
            )
            
        except Exception as e:
            logger.error(f"Error listing applications: {str(e)}")
            raise BadRequestException(f"Failed to list applications: {str(e)}")
    
    @staticmethod
    async def update_application_status(
        application_id: str,
        request: ApplicationUpdate,
        updated_by: str
    ) -> ApplicationResponse:
        """Update application status (shortlist, reject, etc.)"""
        try:
            application = await Application.get(application_id)
            if not application:
                raise NotFoundException(f"Application not found with ID: {application_id}")
            
            # Update status and notes
            application.status = request.status
            if request.notes:
                application.notes = request.notes
            
            application.updated_at = datetime.utcnow()
            await application.save()
            
            logger.info(f"Application {application_id} status updated to {request.status.value} by {updated_by}")
            
            # Get candidate and job details
            candidate = await Candidate.get(application.candidate_id)
            job = await Job.get(application.job_id)
            
            # Convert to response using model_validate for proper date handling
            response = ApplicationResponse.model_validate(application)
            # Override with formatted names
            if candidate:
                response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
            if job:
                response.job_title = job.job_title
            
            return response
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error updating application status: {str(e)}")
            raise BadRequestException(f"Failed to update application status: {str(e)}")
    
    # ===== Interview Management =====
    
    @staticmethod
    async def schedule_interview(
        request: InterviewCreate,
        scheduled_by: str
    ) -> InterviewResponse:
        """Schedule a new interview"""
        try:
            # Verify application exists
            application = await Application.get(request.application_id)
            if not application:
                raise NotFoundException(f"Application not found with ID: {request.application_id}")
            
            # Verify interviewers exist
            for interviewer_id in request.interviewer_ids:
                interviewer = await Employee.get(interviewer_id)
                if not interviewer:
                    raise NotFoundException(f"Interviewer not found with ID: {interviewer_id}")
            
            # Create interview
            interview_data = request.model_dump()
            interview_data["application_id"] = PydanticObjectId(request.application_id)
            interview_data["interviewer_ids"] = [PydanticObjectId(id) for id in request.interviewer_ids]
            
            interview = Interview(**interview_data)
            await interview.insert()
            
            logger.info(f"Interview scheduled for application {request.application_id} by {scheduled_by}")
            
            # Get application, candidate, and job details
            candidate = await Candidate.get(application.candidate_id)
            job = await Job.get(application.job_id)
            
            # Convert to response using model_validate for proper date handling
            response = InterviewResponse.model_validate(interview)
            # Override with formatted names
            if candidate:
                response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
                response.candidate_email = candidate.email
            if job:
                response.job_title = job.job_title
            
            return response
            
        except (NotFoundException, ConflictException):
            raise
        except Exception as e:
            logger.error(f"Error scheduling interview: {str(e)}")
            raise BadRequestException(f"Failed to schedule interview: {str(e)}")
    
    @staticmethod
    async def update_interview(
        interview_id: str,
        request: InterviewUpdate
    ) -> InterviewResponse:
        """Update interview details"""
        try:
            interview = await Interview.get(interview_id)
            if not interview:
                raise NotFoundException(f"Interview not found with ID: {interview_id}")
            
            # Don't allow updating completed or cancelled interviews
            if interview.status in [InterviewStatus.COMPLETED, InterviewStatus.CANCELLED]:
                raise BadRequestException(f"Cannot update {interview.status.value} interviews")
            
            # Update fields
            update_data = request.model_dump(exclude_unset=True)
            
            # Verify interviewers if being updated
            if "interviewer_ids" in update_data:
                for interviewer_id in update_data["interviewer_ids"]:
                    interviewer = await Employee.get(interviewer_id)
                    if not interviewer:
                        raise NotFoundException(f"Interviewer not found with ID: {interviewer_id}")
                update_data["interviewer_ids"] = [PydanticObjectId(id) for id in update_data["interviewer_ids"]]
            
            for field, value in update_data.items():
                setattr(interview, field, value)
            
            interview.updated_at = datetime.utcnow()
            await interview.save()
            
            logger.info(f"Interview {interview_id} updated")
            
            # Get details for response
            application = await Application.get(interview.application_id)
            candidate = await Candidate.get(application.candidate_id) if application else None
            job = await Job.get(application.job_id) if application else None
            
            # Convert to response using model_validate for proper date handling
            response = InterviewResponse.model_validate(interview)
            # Override with formatted names
            if candidate:
                response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
                response.candidate_email = candidate.email
            if job:
                response.job_title = job.job_title
            
            return response
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error updating interview: {str(e)}")
            raise BadRequestException(f"Failed to update interview: {str(e)}")
    
    @staticmethod
    async def cancel_interview(interview_id: str, reason: str) -> InterviewResponse:
        """Cancel an interview"""
        try:
            interview = await Interview.get(interview_id)
            if not interview:
                raise NotFoundException(f"Interview not found with ID: {interview_id}")
            
            # Check if already cancelled or completed
            if interview.status == InterviewStatus.CANCELLED:
                raise BadRequestException("Interview is already cancelled")
            
            if interview.status == InterviewStatus.COMPLETED:
                raise BadRequestException("Cannot cancel completed interview")
            
            interview.status = InterviewStatus.CANCELLED
            interview.cancellation_reason = reason
            interview.updated_at = datetime.utcnow()
            await interview.save()
            
            logger.info(f"Interview {interview_id} cancelled")
            
            # Get details for response
            application = await Application.get(interview.application_id)
            candidate = await Candidate.get(application.candidate_id) if application else None
            job = await Job.get(application.job_id) if application else None
            
            # Convert to response using model_validate for proper date handling
            response = InterviewResponse.model_validate(interview)
            # Override with formatted names
            if candidate:
                response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
                response.candidate_email = candidate.email
            if job:
                response.job_title = job.job_title
            
            return response
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error cancelling interview: {str(e)}")
            raise BadRequestException(f"Failed to cancel interview: {str(e)}")
    
    @staticmethod
    async def get_interview(interview_id: str) -> InterviewResponse:
        """Get interview by ID"""
        try:
            interview = await Interview.get(interview_id)
            if not interview:
                raise NotFoundException(f"Interview not found with ID: {interview_id}")
            
            # Get details for response
            application = await Application.get(interview.application_id)
            candidate = await Candidate.get(application.candidate_id) if application else None
            job = await Job.get(application.job_id) if application else None
            
            # Convert to response using model_validate for proper date handling
            response = InterviewResponse.model_validate(interview)
            # Override with formatted names
            if candidate:
                response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
                response.candidate_email = candidate.email
            if job:
                response.job_title = job.job_title
            
            return response
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching interview: {str(e)}")
            raise BadRequestException(f"Failed to fetch interview: {str(e)}")
    
    @staticmethod
    async def list_interviews(
        pagination: PaginationParams,
        application_id: Optional[str] = None,
        interviewer_id: Optional[str] = None,
        status: Optional[InterviewStatus] = None
    ) -> InterviewListResponse:
        """List interviews with filters"""
        try:
            # Build query filters
            filters = []
            
            if application_id:
                filters.append(Interview.application_id == PydanticObjectId(application_id))
            
            if interviewer_id:
                filters.append(In(PydanticObjectId(interviewer_id), Interview.interviewer_ids))
            
            if status:
                filters.append(Interview.status == status)
            
            # Build query
            if filters:
                query = Interview.find(And(*filters))
            else:
                query = Interview.find()
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            interviews = await query.sort(Interview.scheduled_date).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to response with details using model_validate for proper date handling
            interview_responses = []
            for interview in interviews:
                application = await Application.get(interview.application_id)
                candidate = await Candidate.get(application.candidate_id) if application else None
                job = await Job.get(application.job_id) if application else None
                
                response = InterviewResponse.model_validate(interview)
                # Override with formatted names
                if candidate:
                    response.candidate_name = f"{candidate.first_name} {candidate.last_name}"
                    response.candidate_email = candidate.email
                if job:
                    response.job_title = job.job_title
                interview_responses.append(response)
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(interview_responses)} interviews")
            
            return InterviewListResponse(
                interviews=interview_responses,
                pagination=pagination_meta
            )
            
        except Exception as e:
            logger.error(f"Error listing interviews: {str(e)}")
            raise BadRequestException(f"Failed to list interviews: {str(e)}")

