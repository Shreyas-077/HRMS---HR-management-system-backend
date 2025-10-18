"""
Resume Screening Routes
API endpoints for AI-powered resume screening
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional

from ..controllers.resume_screening_controller import ResumeScreeningController
from ..schemas.resume_screening_schemas import (
    JobScreeningConfigCreate,
    JobScreeningConfigUpdate,
    JobScreeningConfigResponse,
    JobConfigListQuery,
    AnalyzeSingleResumeRequest,
    AnalyzeBulkResumesRequest,
    ResumeScreeningResultResponse,
    ResumeScreeningResultDetailResponse,
    BulkScreeningResultResponse,
    TopCandidateSchema,
    ScreeningResultListQuery
)
from ..middleware.auth import get_current_user
from ..models.user import User
from ..utils.responses import success_response, error_response


router = APIRouter(prefix="/resume-screening", tags=["Resume Screening"])


# ==================== Job Screening Config Endpoints ====================

@router.post(
    "/job-config",
    response_model=JobScreeningConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Job Screening Configuration"
)
async def create_job_config(
    config_data: JobScreeningConfigCreate,
    current_user: User = Depends(get_current_user)
):
    """
    Create a new job screening configuration.
    
    This configuration defines the requirements for resume screening including:
    - Job title and description
    - Required and optional skills
    - Experience and education requirements
    - Target domain
    - AI settings (Gemini)
    """
    try:
        config = await ResumeScreeningController.create_job_config(
            job_title=config_data.job_title,
            job_description=config_data.job_description,
            required_skills=config_data.required_skills,
            optional_skills=config_data.optional_skills,
            custom_keywords=config_data.custom_keywords,
            required_education_level=config_data.required_education_level,
            required_experience_years=config_data.required_experience_years,
            target_domain=config_data.target_domain,
            created_by=str(current_user.id),
            job_id=config_data.job_id,
            use_gemini_ai=config_data.use_gemini_ai,
            gemini_api_key=config_data.gemini_api_key
        )
        
        response_data = config.model_dump()
        if "id" in response_data:
            response_data["id"] = str(response_data["id"])
        else:
            response_data["id"] = str(config.id)
        
        return JobScreeningConfigResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/job-config/{config_id}",
    response_model=JobScreeningConfigResponse,
    summary="Get Job Screening Configuration"
)
async def get_job_config(
    config_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get a specific job screening configuration by ID."""
    try:
        config = await ResumeScreeningController.get_job_config(config_id)
        
        response_data = config.model_dump()
        if "id" in response_data:
            response_data["id"] = str(response_data["id"])
        else:
            response_data["id"] = str(config.id)
        
        return JobScreeningConfigResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get(
    "/job-config",
    response_model=List[JobScreeningConfigResponse],
    summary="List Job Screening Configurations"
)
async def list_job_configs(
    created_by: Optional[str] = None,
    is_active: bool = True,
    limit: int = 50,
    skip: int = 0,
    current_user: User = Depends(get_current_user)
):
    """
    List job screening configurations with optional filters.
    
    Query Parameters:
    - created_by: Filter by creator user ID
    - is_active: Filter by active status
    - limit: Maximum number of results
    - skip: Number of results to skip (pagination)
    """
    try:
        configs = await ResumeScreeningController.list_job_configs(
            created_by=created_by,
            is_active=is_active,
            limit=limit,
            skip=skip
        )
        
        return [
            JobScreeningConfigResponse(
                **{**config.model_dump(), "id": str(config.id)}
            )
            for config in configs
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ==================== Resume Analysis Endpoints ====================

@router.post(
    "/analyze-single",
    response_model=ResumeScreeningResultDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze Single Resume"
)
async def analyze_single_resume(
    request_data: AnalyzeSingleResumeRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Analyze a single resume against job requirements.
    
    This endpoint:
    1. Parses the resume PDF
    2. Extracts skills, experience, education
    3. Matches against job requirements
    4. Calculates scores
    5. Generates AI insights (if Gemini is enabled)
    6. Stores results in database
    
    Returns comprehensive analysis including:
    - Overall score and component scores
    - Matched/missing skills
    - AI recommendations
    - Interview questions (AI-generated)
    - Development roadmap (AI-generated)
    """
    try:
        result = await ResumeScreeningController.analyze_single_resume(
            resume_id=request_data.resume_id,
            job_config_id=request_data.job_config_id,
            custom_skills=request_data.custom_skills
        )
        
        response_data = result.model_dump()
        response_data["id"] = str(result.id)
        
        return ResumeScreeningResultDetailResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post(
    "/analyze-bulk",
    response_model=BulkScreeningResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze Multiple Resumes"
)
async def analyze_bulk_resumes(
    request_data: AnalyzeBulkResumesRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Analyze multiple resumes from a folder.
    
    This endpoint:
    1. Processes all PDF resumes in the specified folder
    2. Analyzes each against job requirements
    3. Ranks candidates by composite score
    4. Generates comparative analysis (AI-enabled)
    5. Stores all results in database
    
    Returns:
    - Summary statistics
    - Ranked candidate list
    - Individual screening results
    - Comparative AI insights (if enabled)
    """
    try:
        result = await ResumeScreeningController.analyze_bulk_resumes(
            resume_folder=request_data.resume_folder,
            job_config_id=request_data.job_config_id,
            custom_skills=request_data.custom_skills
        )
        
        return BulkScreeningResultResponse(**result)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ==================== Screening Results Endpoints ====================

@router.get(
    "/results/{result_id}",
    response_model=ResumeScreeningResultDetailResponse,
    summary="Get Screening Result"
)
async def get_screening_result(
    result_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get detailed screening result by ID."""
    try:
        result = await ResumeScreeningController.get_screening_result(result_id)
        
        response_data = result.model_dump()
        response_data["id"] = str(result.id)
        
        return ResumeScreeningResultDetailResponse(**response_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get(
    "/results",
    response_model=List[ResumeScreeningResultResponse],
    summary="List Screening Results"
)
async def list_screening_results(
    job_config_id: Optional[str] = None,
    candidate_id: Optional[str] = None,
    min_score: Optional[float] = None,
    recommendation: Optional[str] = None,
    limit: int = 50,
    skip: int = 0,
    current_user: User = Depends(get_current_user)
):
    """
    List screening results with optional filters.
    
    Query Parameters:
    - job_config_id: Filter by job configuration
    - candidate_id: Filter by candidate
    - min_score: Minimum overall score
    - recommendation: Filter by recommendation (STRONG_YES, YES, MAYBE, NO, REVIEW)
    - limit: Maximum number of results
    - skip: Number of results to skip (pagination)
    """
    try:
        results = await ResumeScreeningController.list_screening_results(
            job_config_id=job_config_id,
            candidate_id=candidate_id,
            min_score=min_score,
            recommendation=recommendation,
            limit=limit,
            skip=skip
        )
        
        return [
            ResumeScreeningResultResponse(
                id=str(result.id),
                **result.model_dump()
            )
            for result in results
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/top-candidates/{job_config_id}",
    response_model=List[TopCandidateSchema],
    summary="Get Top Candidates"
)
async def get_top_candidates(
    job_config_id: str,
    limit: int = 10,
    current_user: User = Depends(get_current_user)
):
    """
    Get top-ranked candidates for a specific job.
    
    Returns the top candidates sorted by composite score in descending order.
    """
    try:
        results = await ResumeScreeningController.get_top_candidates(
            job_config_id=job_config_id,
            limit=limit
        )
        
        return [
            TopCandidateSchema(
                id=str(result.id),
                **result.model_dump()
            )
            for result in results
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ==================== Statistics Endpoints ====================

@router.get(
    "/stats/job-config/{job_config_id}",
    summary="Get Screening Statistics"
)
async def get_screening_stats(
    job_config_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics for a job screening configuration.
    
    Returns:
    - Total candidates screened
    - Average scores
    - Distribution by recommendation
    - Top skills found
    """
    try:
        results = await ResumeScreeningController.list_screening_results(
            job_config_id=job_config_id,
            limit=1000
        )
        
        if not results:
            return {
                "job_config_id": job_config_id,
                "total_candidates": 0,
                "stats": {}
            }
        
        # Calculate statistics
        total = len(results)
        avg_score = sum(r.overall_score for r in results) / total
        avg_composite = sum(r.composite_score for r in results) / total
        
        # Count by recommendation
        recommendations = {}
        for result in results:
            rec = result.recommendation
            recommendations[rec] = recommendations.get(rec, 0) + 1
        
        # Top skills
        all_skills = []
        for result in results:
            all_skills.extend(result.extracted_skills)
        
        from collections import Counter
        skill_counts = Counter(all_skills)
        top_skills = skill_counts.most_common(20)
        
        return {
            "job_config_id": job_config_id,
            "total_candidates": total,
            "average_overall_score": round(avg_score, 2),
            "average_composite_score": round(avg_composite, 2),
            "recommendations_distribution": recommendations,
            "top_skills": [
                {"skill": skill, "count": count}
                for skill, count in top_skills
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
