"""
Resume Screening Controller
Handles AI-powered resume analysis and bulk screening
"""

import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
from pymongo import DESCENDING

from beanie import PydanticObjectId
from fastapi import UploadFile
from loguru import logger

from ..models.resume import Resume
from ..models.candidate import Candidate
from ..models.job_screening_config import JobScreeningConfig
from ..models.resume_screening_result import ResumeScreeningResult
from ..services.ai_resume_service import get_ai_resume_service
from ..services.file_service import file_service
from ..utils.exceptions import NotFoundException, BadRequestException


class ResumeScreeningController:
    """Controller for AI resume screening operations"""
    
    @staticmethod
    async def create_job_config(
        job_title: str,
        job_description: str,
        required_skills: List[str],
        optional_skills: List[str],
        custom_keywords: List[str],
        required_education_level: int,
        required_experience_years: float,
        target_domain: str,
        created_by: str,
        job_id: Optional[str] = None,
        use_gemini_ai: bool = False,
        gemini_api_key: Optional[str] = None
    ) -> JobScreeningConfig:
        """
        Create a job screening configuration
        
        Args:
            job_title: Title of the job position
            job_description: Detailed job description
            required_skills: List of required skills
            optional_skills: List of optional/nice-to-have skills
            custom_keywords: Additional keywords to match
            required_education_level: Required education level (1-5)
            required_experience_years: Minimum years of experience
            target_domain: Target industry/domain
            created_by: User ID who created the config
            job_id: Optional reference to Job model
            use_gemini_ai: Whether to use Gemini AI
            gemini_api_key: Gemini API key
            
        Returns:
            Created JobScreeningConfig
        """
        try:
            config = JobScreeningConfig(
                job_title=job_title,
                job_description=job_description,
                job_id=job_id,
                required_skills=required_skills,
                optional_skills=optional_skills,
                custom_keywords=custom_keywords,
                required_education_level=required_education_level,
                required_experience_years=required_experience_years,
                target_domain=target_domain,
                use_gemini_ai=use_gemini_ai,
                gemini_api_key=gemini_api_key,
                created_by=created_by
            )
            
            await config.insert()
            logger.info(f"Job screening config created: {config.job_title}")
            
            return config
            
        except Exception as e:
            logger.error(f"Error creating job config: {str(e)}")
            raise BadRequestException(f"Failed to create job config: {str(e)}")
    
    @staticmethod
    async def get_job_config(config_id: str) -> JobScreeningConfig:
        """Get job screening config by ID"""
        config = await JobScreeningConfig.get(config_id)
        if not config:
            raise NotFoundException(f"Job screening config not found with ID: {config_id}")
        return config
    
    @staticmethod
    async def list_job_configs(
        created_by: Optional[str] = None,
        is_active: bool = True,
        limit: int = 50,
        skip: int = 0
    ) -> List[JobScreeningConfig]:
        """List job screening configs"""
        query: Dict[str, Any] = {"is_active": is_active}
        if created_by:
            query["created_by"] = created_by
        
        configs = await JobScreeningConfig.find(query).skip(skip).limit(limit).to_list()
        return configs
    
    @staticmethod
    async def analyze_single_resume(
        resume_id: str,
        job_config_id: str,
        custom_skills: Optional[List[str]] = None
    ) -> ResumeScreeningResult:
        """
        Analyze a single resume against job requirements
        
        Args:
            resume_id: Resume database ID
            job_config_id: Job screening config ID
            custom_skills: Optional custom skills to look for
            
        Returns:
            ResumeScreeningResult with analysis
        """
        try:
            # Get resume
            resume = await Resume.get(resume_id)
            if not resume:
                raise NotFoundException(f"Resume not found with ID: {resume_id}")
            
            # Get job config
            job_config = await JobScreeningConfig.get(job_config_id)
            if not job_config:
                raise NotFoundException(f"Job config not found with ID: {job_config_id}")
            
            # Get candidate
            candidate = await Candidate.get(resume.candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {resume.candidate_id}")
            
            # Prepare job requirements dict
            job_requirements = {
                'job_title': job_config.job_title,
                'job_description': job_config.job_description,
                'required_skills': job_config.required_skills,
                'optional_skills': job_config.optional_skills,
                'custom_keywords': job_config.custom_keywords,
                'required_education_level': job_config.required_education_level,
                'required_experience_years': job_config.required_experience_years,
                'target_domain': job_config.target_domain
            }
            
            # Initialize AI service
            ai_service = get_ai_resume_service(
                use_gemini_ai=job_config.use_gemini_ai,
                gemini_api_key=job_config.gemini_api_key
            )
            
            # Get resume file path
            resume_path = resume.file_url  # Assuming this is the file path
            if not os.path.exists(resume_path):
                raise BadRequestException(f"Resume file not found: {resume_path}")
            
            # Analyze resume
            analysis_result = await ai_service.analyze_single_resume(
                resume_path=resume_path,
                job_requirements=job_requirements,
                custom_skills=custom_skills
            )
            
            if not analysis_result.get('success'):
                raise BadRequestException(f"Resume analysis failed: {analysis_result.get('error')}")
            
            # Extract Gemini analysis if available
            gemini_data = analysis_result.get('gemini_analysis')
            gemini_analysis = None
            ai_recommendation = None
            ai_match_score = None
            ai_strengths = []
            ai_weaknesses = []
            ai_red_flags = []
            ai_standout_features = []
            interview_questions = []
            development_roadmap = None
            
            if gemini_data and gemini_data.get('success'):
                gemini_analysis = gemini_data
                analysis = gemini_data.get('analysis', {})
                ai_recommendation = analysis.get('recommendation')
                ai_match_score = analysis.get('match_score')
                ai_strengths = analysis.get('strengths', [])
                ai_weaknesses = analysis.get('weaknesses', [])
                ai_red_flags = analysis.get('red_flags', [])
                ai_standout_features = analysis.get('standout_features', [])
                
                if 'interview_questions' in gemini_data:
                    iq = gemini_data['interview_questions']
                    if iq.get('success'):
                        interview_questions = iq.get('questions', [])
                
                if 'development_roadmap' in gemini_data:
                    dr = gemini_data['development_roadmap']
                    if dr.get('success'):
                        development_roadmap = dr.get('roadmap', {})
            
            # Create screening result
            screening_result = ResumeScreeningResult(
                resume_id=str(resume.id),
                candidate_id=str(resume.candidate_id),
                job_config_id=str(job_config.id),
                candidate_name=candidate.first_name + " " + candidate.last_name,
                candidate_email=candidate.email,
                file_name=resume.file_name,
                file_path=resume.file_url,
                
                # Scores
                overall_score=analysis_result['scores']['overall_score'],
                composite_score=analysis_result['scores']['overall_score'],
                education_score=analysis_result['scores']['education_score'],
                experience_score=analysis_result['scores']['experience_score'],
                skills_score=analysis_result['scores']['skills_score'],
                domain_score=analysis_result['scores']['domain_score'],
                language_score=analysis_result['scores']['language_score'],
                keyword_coverage=analysis_result['scores']['keyword_coverage'],
                
                # Parsed data
                extracted_skills=analysis_result['parsed_data']['skills'],
                skill_categories=analysis_result['parsed_data']['skill_categories'],
                total_experience_years=analysis_result['parsed_data']['total_experience_years'],
                education_level=analysis_result['parsed_data']['education_level'],
                primary_domain=analysis_result['parsed_data']['primary_domain'],
                domain_confidence=analysis_result['parsed_data']['domain_confidence'],
                experience_details=analysis_result['parsed_data']['experience_details'],
                education_details=analysis_result['parsed_data']['education_details'],
                
                # Skill analysis
                matched_required_skills=analysis_result['skill_analysis']['matched_required_skills'],
                matched_optional_skills=analysis_result['skill_analysis']['matched_optional_skills'],
                missing_required_skills=analysis_result['skill_analysis']['missing_required_skills'],
                matched_keywords=analysis_result['skill_analysis']['matched_keywords'],
                missing_keywords=analysis_result['skill_analysis']['missing_keywords'],
                recommendation=analysis_result['skill_analysis']['recommendation'],
                
                # Detailed scores
                detailed_scores=analysis_result.get('detailed_scores', {}),
                
                # AI analysis
                gemini_analysis=gemini_analysis,
                ai_recommendation=ai_recommendation,
                ai_match_score=ai_match_score,
                ai_strengths=ai_strengths,
                ai_weaknesses=ai_weaknesses,
                ai_red_flags=ai_red_flags,
                ai_standout_features=ai_standout_features,
                interview_questions=interview_questions,
                development_roadmap=development_roadmap,
                
                # Context
                screening_type="single",
                job_title=job_config.job_title,
                job_requirements_snapshot=job_requirements,
                full_analysis_data=analysis_result,
                
                # Metadata
                analysis_completed=True
            )
            
            await screening_result.insert()
            
            # Update resume with screening result reference
            resume.screening_result_id = str(screening_result.id)
            resume.latest_job_config_id = str(job_config.id)
            resume.ai_analysis_completed = True
            resume.ai_analysis_date = datetime.utcnow()
            resume.overall_score = screening_result.overall_score
            resume.education_score = screening_result.education_score
            resume.experience_score = screening_result.experience_score
            resume.skills_score = screening_result.skills_score
            resume.domain_score = screening_result.domain_score
            resume.language_quality_score = screening_result.language_score
            resume.extracted_skills = screening_result.extracted_skills
            resume.skill_categories = screening_result.skill_categories
            resume.total_experience = screening_result.total_experience_years
            resume.highest_education = screening_result.education_level
            resume.domain_detected = screening_result.primary_domain
            resume.updated_at = datetime.utcnow()
            
            await resume.save()
            
            logger.info(f"Resume analysis completed for {screening_result.candidate_name}. Score: {screening_result.overall_score}")
            
            return screening_result
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error analyzing resume: {str(e)}")
            raise BadRequestException(f"Failed to analyze resume: {str(e)}")
    
    @staticmethod
    async def analyze_bulk_resumes(
        resume_folder: str,
        job_config_id: str,
        custom_skills: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Analyze multiple resumes from a folder
        
        Args:
            resume_folder: Path to folder containing resume PDFs
            job_config_id: Job screening config ID
            custom_skills: Optional custom skills
            
        Returns:
            Dictionary with bulk screening results
        """
        try:
            # Get job config
            job_config = await JobScreeningConfig.get(job_config_id)
            if not job_config:
                raise NotFoundException(f"Job config not found with ID: {job_config_id}")
            
            # Prepare job requirements
            job_requirements = {
                'job_title': job_config.job_title,
                'job_description': job_config.job_description,
                'required_skills': job_config.required_skills,
                'optional_skills': job_config.optional_skills,
                'custom_keywords': job_config.custom_keywords,
                'required_education_level': job_config.required_education_level,
                'required_experience_years': job_config.required_experience_years,
                'target_domain': job_config.target_domain
            }
            
            # Initialize AI service
            ai_service = get_ai_resume_service(
                use_gemini_ai=job_config.use_gemini_ai,
                gemini_api_key=job_config.gemini_api_key
            )
            
            # Analyze resumes
            bulk_result = await ai_service.analyze_bulk_resumes(
                resume_folder=resume_folder,
                job_requirements=job_requirements,
                custom_skills=custom_skills
            )
            
            if not bulk_result.get('success'):
                raise BadRequestException(f"Bulk analysis failed: {bulk_result.get('error')}")
            
            # Store results in database
            screening_results = []
            
            for idx, candidate_result in enumerate(bulk_result.get('ranked_candidates', []), 1):
                try:
                    # Create screening result
                    screening_result = ResumeScreeningResult(
                        resume_id="",  # Will be updated if resume exists in DB
                        candidate_id="",  # Will be updated if candidate exists
                        job_config_id=str(job_config.id),
                        candidate_name=candidate_result.get('candidate_name', 'Unknown'),
                        candidate_email=candidate_result.get('email', ''),
                        file_name=candidate_result.get('file_name', ''),
                        file_path=candidate_result.get('file_name', ''),
                        
                        # Scores
                        overall_score=candidate_result.get('overall_score', 0),
                        composite_score=candidate_result.get('composite_score', 0),
                        education_score=candidate_result.get('education_score', 0),
                        experience_score=candidate_result.get('experience_score', 0),
                        skills_score=candidate_result.get('skill_match_score', 0),
                        domain_score=candidate_result.get('domain_score', 0),
                        language_score=candidate_result.get('language_score', 0),
                        keyword_coverage=candidate_result.get('keyword_coverage', 0),
                        
                        # Basic data
                        total_experience_years=candidate_result.get('total_years_experience', 0),
                        education_level=candidate_result.get('education_level', 'Not specified'),
                        primary_domain=candidate_result.get('primary_domain', 'General'),
                        
                        recommendation=candidate_result.get('recommendation', 'REVIEW'),
                        ranking=idx,
                        
                        # Context
                        screening_type="bulk",
                        job_title=job_config.job_title,
                        job_requirements_snapshot=job_requirements,
                        full_analysis_data=candidate_result,
                        
                        analysis_completed=True
                    )
                    
                    await screening_result.insert()
                    screening_results.append(screening_result)
                    
                except Exception as e:
                    logger.warning(f"Failed to save screening result for {candidate_result.get('file_name')}: {e}")
            
            logger.info(f"Bulk screening completed. Processed {len(screening_results)} resumes")
            
            return {
                'success': True,
                'total_processed': len(screening_results),
                'job_config_id': str(job_config.id),
                'job_title': job_config.job_title,
                'screening_results': [
                    {
                        'id': str(sr.id),
                        'candidate_name': sr.candidate_name,
                        'overall_score': sr.overall_score,
                        'ranking': sr.ranking,
                        'recommendation': sr.recommendation
                    }
                    for sr in screening_results
                ],
                'summary': bulk_result.get('summary', {}),
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error in bulk screening: {str(e)}")
            raise BadRequestException(f"Failed to perform bulk screening: {str(e)}")
    
    @staticmethod
    async def get_screening_result(result_id: str) -> ResumeScreeningResult:
        """Get screening result by ID"""
        result = await ResumeScreeningResult.get(result_id)
        if not result:
            raise NotFoundException(f"Screening result not found with ID: {result_id}")
        return result
    
    @staticmethod
    async def list_screening_results(
        job_config_id: Optional[str] = None,
        candidate_id: Optional[str] = None,
        min_score: Optional[float] = None,
        recommendation: Optional[str] = None,
        limit: int = 50,
        skip: int = 0
    ) -> List[ResumeScreeningResult]:
        """List screening results with filters"""
        query = {}
        
        if job_config_id:
            query["job_config_id"] = job_config_id
        
        if candidate_id:
            query["candidate_id"] = candidate_id
        
        if min_score is not None:
            query["overall_score"] = {"$gte": min_score}
        
        if recommendation:
            query["recommendation"] = recommendation
        
        results = await ResumeScreeningResult.find(query)\
            .sort("-composite_score")\
            .skip(skip)\
            .limit(limit)\
            .to_list()
        
        return results
    
    @staticmethod
    async def get_top_candidates(
        job_config_id: str,
        limit: int = 10
    ) -> List[ResumeScreeningResult]:
        """Get top candidates for a job"""
        results = await ResumeScreeningResult.find({"job_config_id": job_config_id})\
            .sort("-composite_score")\
            .limit(limit)\
            .to_list()
        
        return results
