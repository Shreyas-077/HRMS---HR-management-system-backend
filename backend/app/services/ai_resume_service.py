"""
AI Resume Screening Service
Integrates the AI resume analysis features with the backend
"""

import os
import sys
from typing import Dict, List, Optional, Any, TYPE_CHECKING
from pathlib import Path
from datetime import datetime
from loguru import logger

# Add AI services to Python path
AI_SERVICES_PATH = Path(__file__).parent.parent.parent.parent / "ai-services" / "resume_analysis_feature"
sys.path.insert(0, str(AI_SERVICES_PATH))

# Type checking imports (these don't run at runtime, only for IDE)
if TYPE_CHECKING:
    from enhanced_resume_parser import EnhancedResumeParser  # type: ignore
    from skill_matcher import SkillMatcher  # type: ignore
    from resume_scorer import ResumeScorer  # type: ignore
    from bulk_resume_screener import BulkResumeScreener  # type: ignore
    from gemini_analyzer import GeminiResumeAnalyzer  # type: ignore

# Runtime imports with error handling
try:
    from enhanced_resume_parser import EnhancedResumeParser  # type: ignore # noqa: F811
    from skill_matcher import SkillMatcher  # type: ignore # noqa: F811
    from resume_scorer import ResumeScorer  # type: ignore # noqa: F811
    from bulk_resume_screener import BulkResumeScreener  # type: ignore # noqa: F811
    from gemini_analyzer import GeminiResumeAnalyzer  # type: ignore # noqa: F811
    AI_COMPONENTS_AVAILABLE = True
except ImportError as e:
    logger.warning(f"AI components import warning: {e}")
    # Fallback to None if imports fail
    EnhancedResumeParser = None  # type: ignore
    SkillMatcher = None  # type: ignore
    ResumeScorer = None  # type: ignore
    BulkResumeScreener = None  # type: ignore
    GeminiResumeAnalyzer = None  # type: ignore
    AI_COMPONENTS_AVAILABLE = False


class AIResumeService:
    """
    Service for AI-powered resume screening and analysis
    Integrates with the AI resume analysis features without Streamlit UI
    """
    
    def __init__(self, use_gemini_ai: bool = False, gemini_api_key: Optional[str] = None):
        """
        Initialize AI Resume Service
        
        Args:
            use_gemini_ai: Whether to use Gemini AI for advanced analysis
            gemini_api_key: Gemini API key (optional, defaults to environment variable)
        """
        self.use_gemini_ai = use_gemini_ai
        
        # Check if AI components are available
        if not AI_COMPONENTS_AVAILABLE:
            logger.error("AI components not available. Please ensure ai-services are properly installed.")
            raise ImportError("AI components not available")
        
        # Initialize AI components
        if EnhancedResumeParser is not None:
            self.parser = EnhancedResumeParser()
            self.matcher = SkillMatcher(use_ai=use_gemini_ai)  # type: ignore
            self.scorer = ResumeScorer()  # type: ignore
            self.screener = BulkResumeScreener(use_ai=use_gemini_ai)  # type: ignore
            
            # Initialize Gemini analyzer if enabled
            self.gemini_analyzer = None
            if use_gemini_ai and GeminiResumeAnalyzer is not None:
                try:
                    self.gemini_analyzer = GeminiResumeAnalyzer(api_key=gemini_api_key)
                    logger.info("Gemini AI analyzer initialized successfully")
                except Exception as e:
                    logger.warning(f"Failed to initialize Gemini AI: {e}")
                    self.use_gemini_ai = False
        else:
            logger.error("AI components not available. Please ensure ai-services are properly installed.")
            raise ImportError("AI components not available")
    
    async def analyze_single_resume(
        self, 
        resume_path: str, 
        job_requirements: Dict[str, Any],
        custom_skills: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Analyze a single resume against job requirements
        
        Args:
            resume_path: Path to the resume PDF file
            job_requirements: Dictionary containing job requirements
            custom_skills: Optional list of custom skills to look for
            
        Returns:
            Dictionary with complete analysis results
        """
        try:
            logger.info(f"Analyzing resume: {resume_path}")
            
            # Parse resume
            parsed_data = self.parser.parse_resume(resume_path, custom_skills)
            
            if 'error' in parsed_data:
                return {
                    'success': False,
                    'error': parsed_data['error']
                }
            
            # Calculate scores
            overall_score = self.scorer.calculate_overall_score(
                parsed_data,
                job_requirements
            )
            
            # Skill matching
            skill_match = self.matcher.match_against_job_description(
                parsed_data,
                job_requirements.get('job_description', ''),
                job_requirements.get('required_skills', []),
                job_requirements.get('optional_skills', []),
                job_requirements.get('custom_keywords', [])
            )
            
            # Gemini AI analysis (if enabled)
            gemini_analysis = None
            if self.use_gemini_ai and self.gemini_analyzer:
                try:
                    gemini_analysis = self.gemini_analyzer.analyze_resume_quality(
                        parsed_data,
                        job_requirements
                    )
                    
                    # Generate interview questions if successful
                    if gemini_analysis.get('success'):
                        interview_questions = self.gemini_analyzer.generate_interview_questions(
                            parsed_data,
                            job_requirements
                        )
                        gemini_analysis['interview_questions'] = interview_questions
                        
                        # Generate development roadmap
                        roadmap = self.gemini_analyzer.generate_development_roadmap(
                            parsed_data,
                            job_requirements
                        )
                        gemini_analysis['development_roadmap'] = roadmap
                        
                except Exception as e:
                    logger.warning(f"Gemini analysis failed: {e}")
                    gemini_analysis = {'success': False, 'error': str(e)}
            
            # Compile comprehensive results
            result = {
                'success': True,
                'timestamp': datetime.utcnow().isoformat(),
                'file_name': os.path.basename(resume_path),
                
                # Basic info
                'candidate_info': {
                    'name': parsed_data.get('basic_info', {}).get('name', 'Unknown'),
                    'email': parsed_data.get('basic_info', {}).get('email', ''),
                    'phone': parsed_data.get('basic_info', {}).get('phone', ''),
                },
                
                # Scores
                'scores': {
                    'overall_score': overall_score['overall_score'],
                    'education_score': overall_score['education_component']['education_score'],
                    'experience_score': overall_score['experience_component']['experience_score'],
                    'skills_score': skill_match['skill_match']['overall_skill_score'],
                    'domain_score': overall_score['domain_component']['domain_alignment_score'],
                    'language_score': overall_score['language_component']['score'],
                    'keyword_coverage': skill_match['keyword_analysis']['coverage_percentage'],
                },
                
                # Parsed data
                'parsed_data': {
                    'skills': parsed_data.get('skills', {}).get('skills', []),
                    'skill_categories': parsed_data.get('skills', {}).get('by_category', {}),
                    'total_experience_years': parsed_data.get('experience', {}).get('total_years', 0),
                    'experience_details': parsed_data.get('experience', {}).get('jobs', []),
                    'education_level': parsed_data.get('education', {}).get('degree', 'Not specified'),
                    'education_details': parsed_data.get('education', {}).get('details', []),
                    'primary_domain': parsed_data.get('domain', {}).get('primary_domain', 'General'),
                    'domain_confidence': parsed_data.get('domain', {}).get('confidence', 0),
                },
                
                # Skill matching details
                'skill_analysis': {
                    'matched_required_skills': skill_match['skill_match']['matched_required'],
                    'matched_optional_skills': skill_match['skill_match']['matched_optional'],
                    'missing_required_skills': skill_match['skill_match']['missing_required'],
                    'matched_keywords': skill_match['keyword_analysis']['matched'],
                    'missing_keywords': skill_match['keyword_analysis']['missing'],
                    'recommendation': skill_match['recommendation'],
                },
                
                # Detailed component scores
                'detailed_scores': {
                    'education_component': overall_score['education_component'],
                    'experience_component': overall_score['experience_component'],
                    'domain_component': overall_score['domain_component'],
                    'language_component': overall_score['language_component'],
                },
                
                # AI analysis (if available)
                'gemini_analysis': gemini_analysis,
                
                # Full parsed data for reference
                'full_parsed_data': parsed_data
            }
            
            logger.info(f"Resume analysis completed. Overall score: {result['scores']['overall_score']}")
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing resume: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    async def analyze_bulk_resumes(
        self,
        resume_folder: str,
        job_requirements: Dict[str, Any],
        custom_skills: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Analyze multiple resumes from a folder
        
        Args:
            resume_folder: Path to folder containing resume PDFs
            job_requirements: Dictionary containing job requirements
            custom_skills: Optional list of custom skills to look for
            
        Returns:
            Dictionary with bulk screening results and rankings
        """
        try:
            logger.info(f"Starting bulk resume screening from: {resume_folder}")
            
            # Use bulk screener
            screening_results = self.screener.screen_resumes(
                resume_folder,
                job_requirements,
                custom_skills
            )
            
            # Add Gemini analysis for top candidates if enabled
            if self.use_gemini_ai and self.gemini_analyzer and 'ranked_candidates' in screening_results:
                top_candidates = screening_results['ranked_candidates'][:5]  # Top 5 candidates
                
                gemini_analyses = []
                for candidate in top_candidates:
                    try:
                        parsed_data = candidate.get('detailed_analysis', {}).get('parsed_data', {})
                        if parsed_data:
                            analysis = self.gemini_analyzer.analyze_resume_quality(
                                parsed_data,
                                job_requirements
                            )
                            gemini_analyses.append({
                                'candidate_name': candidate.get('candidate_name'),
                                'file_name': candidate.get('file_name'),
                                'analysis': analysis
                            })
                    except Exception as e:
                        logger.warning(f"Gemini analysis failed for {candidate.get('file_name')}: {e}")
                
                screening_results['gemini_analyses'] = gemini_analyses
                
                # Generate comparative analysis if we have multiple candidates
                if len(top_candidates) > 1:
                    try:
                        comparison = self.gemini_analyzer.compare_candidates(
                            [c.get('detailed_analysis', {}).get('parsed_data', {}) for c in top_candidates],
                            job_requirements
                        )
                        screening_results['comparative_analysis'] = comparison
                    except Exception as e:
                        logger.warning(f"Comparative analysis failed: {e}")
            
            screening_results['success'] = True
            screening_results['timestamp'] = datetime.utcnow().isoformat()
            
            logger.info(f"Bulk screening completed. Processed {screening_results.get('successfully_processed', 0)} resumes")
            return screening_results
            
        except Exception as e:
            logger.error(f"Error in bulk screening: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    async def extract_resume_data(self, resume_path: str, custom_skills: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Extract structured data from a resume without job matching
        
        Args:
            resume_path: Path to the resume PDF file
            custom_skills: Optional list of custom skills to look for
            
        Returns:
            Dictionary with parsed resume data
        """
        try:
            logger.info(f"Extracting data from resume: {resume_path}")
            
            parsed_data = self.parser.parse_resume(resume_path, custom_skills)
            
            if 'error' in parsed_data:
                return {
                    'success': False,
                    'error': parsed_data['error']
                }
            
            return {
                'success': True,
                'timestamp': datetime.utcnow().isoformat(),
                'file_name': os.path.basename(resume_path),
                'data': parsed_data
            }
            
        except Exception as e:
            logger.error(f"Error extracting resume data: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    def validate_job_requirements(self, job_requirements: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate job requirements structure
        
        Args:
            job_requirements: Dictionary containing job requirements
            
        Returns:
            Validation result with any errors
        """
        errors = []
        
        # Required fields
        if not job_requirements.get('job_title'):
            errors.append("job_title is required")
        
        if not job_requirements.get('job_description'):
            errors.append("job_description is required")
        
        # Check skills
        required_skills = job_requirements.get('required_skills', [])
        if not isinstance(required_skills, list):
            errors.append("required_skills must be a list")
        
        optional_skills = job_requirements.get('optional_skills', [])
        if not isinstance(optional_skills, list):
            errors.append("optional_skills must be a list")
        
        # Check numeric fields
        required_education = job_requirements.get('required_education_level', 3)
        if not isinstance(required_education, (int, float)) or required_education < 1 or required_education > 5:
            errors.append("required_education_level must be between 1 and 5")
        
        required_experience = job_requirements.get('required_experience_years', 0)
        if not isinstance(required_experience, (int, float)) or required_experience < 0:
            errors.append("required_experience_years must be a positive number")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }


# Singleton instance
_ai_resume_service: Optional[AIResumeService] = None


def get_ai_resume_service(
    use_gemini_ai: bool = False,
    gemini_api_key: Optional[str] = None
) -> AIResumeService:
    """
    Get or create AI Resume Service singleton
    
    Args:
        use_gemini_ai: Whether to use Gemini AI
        gemini_api_key: Gemini API key
        
    Returns:
        AIResumeService instance
    """
    global _ai_resume_service
    
    if _ai_resume_service is None:
        _ai_resume_service = AIResumeService(
            use_gemini_ai=use_gemini_ai,
            gemini_api_key=gemini_api_key
        )
    
    return _ai_resume_service
