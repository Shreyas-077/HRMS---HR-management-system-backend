"""
Resume Controller
Handles business logic for resume management with file uploads
"""

from datetime import datetime
from typing import List, Optional

from beanie import PydanticObjectId
from beanie.operators import And
from fastapi import UploadFile
from loguru import logger

from ..models.resume import Resume
from ..models.candidate import Candidate
from ..schemas.resume_schemas import ResumeResponse, ResumeListResponse
from ..schemas.common_schemas import PaginationParams, PaginationMeta
from ..services.file_service import file_service
from ..utils.exceptions import NotFoundException, BadRequestException


class ResumeController:
    """Controller for resume operations"""
    
    @staticmethod
    async def upload_resume(
        candidate_id: str,
        file: UploadFile,
        resume_title: Optional[str] = None
    ) -> ResumeResponse:
        """
        Upload a resume for a candidate
        
        Args:
            candidate_id: Candidate's database ID
            file: Resume file (PDF, DOC, DOCX)
            resume_title: Optional title for the resume
            
        Returns:
            ResumeResponse with file information
            
        Raises:
            NotFoundException: If candidate not found
            BadRequestException: If file validation fails
        """
        try:
            # Verify candidate exists
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Upload file
            file_info = await file_service.upload_resume(
                file=file,
                candidate_id=candidate_id,
                validate_content=True
            )
            
            # Create resume record
            resume_data = {
                "candidate_id": PydanticObjectId(candidate_id),
                "file_name": file_info["filename"],
                "original_file_name": file_info["original_filename"],
                "file_path": file_info["file_path"],
                "file_size": file_info["file_size"],
                "content_type": file_info["content_type"],
                "file_hash": file_info["file_hash"],
                "title": resume_title or file_info["original_filename"],
                "uploaded_at": file_info["uploaded_at"],
            }
            
            resume = Resume(**resume_data)
            await resume.insert()
            
            logger.info(f"Resume uploaded for candidate {candidate_id}: {file_info['filename']}")
            
            # Convert to response
            response_data = resume.model_dump()
            response_data["id"] = str(resume.id)
            response_data["candidate_id"] = str(resume.candidate_id)
            response_data["candidate_name"] = f"{candidate.first_name} {candidate.last_name}"
            
            return ResumeResponse(**response_data)
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error uploading resume: {str(e)}")
            raise BadRequestException(f"Failed to upload resume: {str(e)}")
    
    @staticmethod
    async def get_resume(resume_id: str) -> ResumeResponse:
        """Get resume by ID"""
        try:
            resume = await Resume.get(resume_id)
            if not resume:
                raise NotFoundException(f"Resume not found with ID: {resume_id}")
            
            # Get candidate name
            candidate = await Candidate.get(resume.candidate_id)
            candidate_name = f"{candidate.first_name} {candidate.last_name}" if candidate else "Unknown"
            
            # Convert to response
            response_data = resume.model_dump()
            response_data["id"] = str(resume.id)
            response_data["candidate_id"] = str(resume.candidate_id)
            response_data["candidate_name"] = candidate_name
            
            return ResumeResponse(**response_data)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching resume: {str(e)}")
            raise BadRequestException(f"Failed to fetch resume: {str(e)}")
    
    @staticmethod
    async def get_candidate_resumes(
        candidate_id: str,
        pagination: PaginationParams
    ) -> ResumeListResponse:
        """Get all resumes for a candidate"""
        try:
            # Verify candidate exists
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Build query
            query = Resume.find(Resume.candidate_id == PydanticObjectId(candidate_id))
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            resumes = await query.sort(-Resume.uploaded_at).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to response
            candidate_name = f"{candidate.first_name} {candidate.last_name}"
            resume_responses = []
            
            for resume in resumes:
                response_data = resume.model_dump()
                response_data["id"] = str(resume.id)
                response_data["candidate_id"] = str(resume.candidate_id)
                response_data["candidate_name"] = candidate_name
                resume_responses.append(ResumeResponse(**response_data))
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(resume_responses)} resumes for candidate {candidate_id}")
            
            return ResumeListResponse(
                resumes=resume_responses,
                pagination=pagination_meta
            )
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching candidate resumes: {str(e)}")
            raise BadRequestException(f"Failed to fetch candidate resumes: {str(e)}")
    
    @staticmethod
    async def delete_resume(resume_id: str) -> dict:
        """Delete a resume and its file"""
        try:
            resume = await Resume.get(resume_id)
            if not resume:
                raise NotFoundException(f"Resume not found with ID: {resume_id}")
            
            # Delete file from storage
            file_deleted = await file_service.delete_file(resume.file_path)
            
            if not file_deleted:
                logger.warning(f"File not found in storage: {resume.file_path}")
            
            # Delete database record
            await resume.delete()
            
            logger.info(f"Resume deleted: {resume_id}")
            
            return {
                "message": "Resume deleted successfully",
                "file_deleted": file_deleted
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error deleting resume: {str(e)}")
            raise BadRequestException(f"Failed to delete resume: {str(e)}")
    
    @staticmethod
    async def update_resume_metadata(
        resume_id: str,
        title: Optional[str] = None,
        parsed_data: Optional[dict] = None
    ) -> ResumeResponse:
        """Update resume metadata (title, parsed data, etc.)"""
        try:
            resume = await Resume.get(resume_id)
            if not resume:
                raise NotFoundException(f"Resume not found with ID: {resume_id}")
            
            # Update fields
            if title:
                resume.title = title
            
            if parsed_data:
                resume.parsed_data = parsed_data
                resume.parsed_at = datetime.utcnow()
            
            resume.updated_at = datetime.utcnow()
            await resume.save()
            
            logger.info(f"Resume metadata updated: {resume_id}")
            
            # Get candidate name
            candidate = await Candidate.get(resume.candidate_id)
            candidate_name = f"{candidate.first_name} {candidate.last_name}" if candidate else "Unknown"
            
            # Convert to response
            response_data = resume.model_dump()
            response_data["id"] = str(resume.id)
            response_data["candidate_id"] = str(resume.candidate_id)
            response_data["candidate_name"] = candidate_name
            
            return ResumeResponse(**response_data)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error updating resume metadata: {str(e)}")
            raise BadRequestException(f"Failed to update resume metadata: {str(e)}")

