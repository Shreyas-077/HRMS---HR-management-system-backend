"""
Type stubs for AI services
These help IDEs understand the AI component imports
"""

from typing import Dict, List, Optional, Any

class EnhancedResumeParser:
    """Enhanced resume parser with comprehensive extraction capabilities"""
    def __init__(self) -> None: ...
    def parse_resume(self, pdf_path: str, custom_skills: Optional[List[str]] = None) -> Dict[str, Any]: ...
    def extract_text_from_pdf(self, pdf_path: str) -> str: ...

class SkillMatcher:
    """Skill matching and analysis"""
    def __init__(self, use_ai: bool = False) -> None: ...
    def match_against_job_description(
        self, 
        parsed_resume: Dict[str, Any],
        job_description: str,
        required_skills: List[str],
        optional_skills: List[str],
        custom_keywords: List[str]
    ) -> Dict[str, Any]: ...

class ResumeScorer:
    """Resume scoring system"""
    def __init__(self) -> None: ...
    def calculate_overall_score(
        self,
        parsed_data: Dict[str, Any],
        job_requirements: Dict[str, Any]
    ) -> Dict[str, Any]: ...

class BulkResumeScreener:
    """Bulk resume screening and comparison system"""
    def __init__(self, use_ai: bool = False) -> None: ...
    def screen_resumes(
        self,
        resume_folder: str,
        job_requirements: Dict[str, Any],
        custom_skills: Optional[List[str]] = None
    ) -> Dict[str, Any]: ...

class GeminiResumeAnalyzer:
    """Gemini LLM-powered resume analyzer"""
    def __init__(self, api_key: Optional[str] = None) -> None: ...
    def analyze_resume(
        self,
        resume_data: Dict[str, Any],
        job_config: Dict[str, Any]
    ) -> Dict[str, Any]: ...
    def analyze_resume_quality(
        self,
        resume_data: Dict[str, Any],
        job_config: Dict[str, Any]
    ) -> Dict[str, Any]: ...
    def generate_interview_questions(
        self,
        resume_data: Dict[str, Any],
        job_config: Dict[str, Any]
    ) -> Dict[str, Any]: ...
    def generate_development_roadmap(
        self,
        resume_data: Dict[str, Any],
        job_config: Dict[str, Any]
    ) -> Dict[str, Any]: ...
    def compare_candidates(
        self,
        candidates_data: List[Dict[str, Any]],
        job_config: Dict[str, Any]
    ) -> Dict[str, Any]: ...
