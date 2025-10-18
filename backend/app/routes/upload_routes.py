"""
Upload Routes
Handles file upload operations for resumes and documents
"""

from fastapi import APIRouter, Depends, UploadFile, File, Query, Form, status
from fastapi.responses import FileResponse
from typing import Annotated, Optional

from ..controllers.resume_controller import ResumeController
from ..schemas.resume_schemas import ResumeResponse, ResumeListResponse
from ..schemas.common_schemas import PaginationParams
from ..middleware.auth import get_current_user
from ..models.user import User
from ..services.file_service import file_service
from ..utils.responses import success_response
from ..utils.exceptions import NotFoundException

router = APIRouter(prefix="/uploads", tags=["File Uploads"])


# ===== Resume Upload Routes =====

@router.post(
    "/resumes",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Upload resume",
    description="Upload a resume file for a candidate"
)
async def upload_resume(
    current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(..., description="Resume file (PDF, DOC, DOCX, max 5MB)"),
    title: Optional[str] = Form(None, description="Optional resume title")
):
    """
    Upload a resume file.
    
    - Accepts PDF, DOC, DOCX formats
    - Maximum file size: 5 MB
    - File is validated and stored securely
    - Virus scanning (if enabled)
    """
    resume = await ResumeController.upload_resume(
        candidate_id=str(current_user.id),
        file=file,
        resume_title=title
    )
    return success_response(
        data=resume.model_dump(),
        message="Resume uploaded successfully"
    )


@router.get(
    "/resumes/{resume_id}",
    response_model=dict,
    summary="Get resume",
    description="Get resume information by ID"
)
async def get_resume(
    resume_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get resume information by ID.
    """
    resume = await ResumeController.get_resume(resume_id)
    return success_response(
        data=resume.model_dump(),
        message="Resume retrieved successfully"
    )


@router.get(
    "/resumes/candidate/{candidate_id}",
    response_model=dict,
    summary="Get candidate resumes",
    description="Get all resumes for a candidate"
)
async def get_candidate_resumes(
    candidate_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100)
):
    """
    Get all resumes uploaded by a candidate.
    
    Returns resumes sorted by upload date (most recent first).
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    result = await ResumeController.get_candidate_resumes(candidate_id, pagination)
    return success_response(
        data=result.model_dump(),
        message="Resumes retrieved successfully"
    )


@router.delete(
    "/resumes/{resume_id}",
    response_model=dict,
    summary="Delete resume",
    description="Delete a resume and its file"
)
async def delete_resume(
    resume_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Delete a resume and its associated file.
    
    - Removes file from storage
    - Removes database record
    """
    result = await ResumeController.delete_resume(resume_id)
    return success_response(
        data=result,
        message="Resume deleted successfully"
    )


@router.put(
    "/resumes/{resume_id}/metadata",
    response_model=dict,
    summary="Update resume metadata",
    description="Update resume title or parsed data"
)
async def update_resume_metadata(
    resume_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    title: Optional[str] = Form(None, description="Resume title"),
    parsed_data: Optional[str] = Form(None, description="Parsed resume data (JSON string)")
):
    """
    Update resume metadata.
    
    - Update resume title
    - Store parsed resume data from AI service
    """
    import json
    
    parsed = None
    if parsed_data:
        try:
            parsed = json.loads(parsed_data)
        except json.JSONDecodeError:
            from ..utils.exceptions import BadRequestException
            raise BadRequestException("Invalid JSON format for parsed_data")
    
    resume = await ResumeController.update_resume_metadata(
        resume_id=resume_id,
        title=title,
        parsed_data=parsed
    )
    return success_response(
        data=resume.model_dump(),
        message="Resume metadata updated successfully"
    )


@router.get(
    "/resumes/{resume_id}/download",
    summary="Download resume file",
    description="Download the actual resume file",
    response_class=FileResponse
)
async def download_resume(
    resume_id: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Download resume file.
    
    Returns the actual file for download.
    """
    # Get resume information
    resume = await ResumeController.get_resume(resume_id)
    
    # Check if file exists
    file_info = file_service.get_file_info(resume.file_path)
    if not file_info:
        raise NotFoundException("Resume file not found in storage")
    
    # Return file for download
    return FileResponse(
        path=resume.file_path,
        filename=resume.original_file_name,
        media_type=resume.content_type
    )


# ===== General Document Upload Routes =====

@router.post(
    "/documents",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Upload document",
    description="Upload a general document"
)
async def upload_document(
    current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(..., description="Document file (PDF, DOC, DOCX, XLS, XLSX, TXT, CSV, max 10MB)"),
    category: str = Form("general", description="Document category")
):
    """
    Upload a general document.
    
    - Accepts PDF, DOC, DOCX, XLS, XLSX, TXT, CSV formats
    - Maximum file size: 10 MB
    - Categorized storage
    """
    file_info = await file_service.upload_document(
        file=file,
        category=category,
        validate_content=True
    )
    return success_response(
        data=file_info,
        message="Document uploaded successfully"
    )


@router.post(
    "/images",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Upload image",
    description="Upload an image file"
)
async def upload_image(
    current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(..., description="Image file (JPEG, PNG, GIF, WEBP, max 2MB)"),
    category: str = Form("profile", description="Image category")
):
    """
    Upload an image file.
    
    - Accepts JPEG, PNG, GIF, WEBP formats
    - Maximum file size: 2 MB
    - Suitable for profile pictures, company logos, etc.
    """
    file_info = await file_service.upload_image(
        file=file,
        category=category
    )
    return success_response(
        data=file_info,
        message="Image uploaded successfully"
    )


# ===== File Management Routes =====

@router.get(
    "/info",
    response_model=dict,
    summary="Get file information",
    description="Get information about uploaded files"
)
async def get_file_info(
    current_user: Annotated[User, Depends(get_current_user)],
    file_path: str = Query(..., description="File path to get info for")
):
    """
    Get information about a file.
    
    Returns file metadata (size, dates, etc.)
    """
    info = file_service.get_file_info(file_path)
    
    if not info:
        raise NotFoundException("File not found")
    
    return success_response(
        data=info,
        message="File information retrieved successfully"
    )


@router.post(
    "/cleanup-temp",
    response_model=dict,
    summary="Cleanup temporary files",
    description="Remove old temporary files (Admin only)"
)
async def cleanup_temp_files(
    current_user: Annotated[User, Depends(get_current_user)],
    older_than_hours: int = Query(24, ge=1, le=720, description="Delete files older than this many hours")
):
    """
    Clean up temporary files older than specified hours.
    
    - Default: 24 hours
    - Admin only operation
    """
    from ..middleware.auth import require_admin
    from ..models.user import UserRole
    
    # Verify admin
    if current_user.role != UserRole.ADMIN:
        from ..utils.exceptions import UnauthorizedException
        raise UnauthorizedException("Admin access required")
    
    deleted_count = await file_service.cleanup_temp_files(older_than_hours)
    
    return success_response(
        data={"deleted_count": deleted_count},
        message=f"Cleaned up {deleted_count} temporary files"
    )
