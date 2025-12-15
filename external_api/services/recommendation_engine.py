"""
Simplified Recommendation Engine Service

This module implements a basic keyword-based recommendation engine that matches
resume data against company information. It builds upon the existing JobHelper
matching logic and provides explainable recommendations.

The engine focuses on:
1. Skill keyword matching between resume skills and company descriptions
2. Experience level matching (junior/mid/senior) based on years of experience
3. Company stage filtering based on user preferences
4. Clear, explainable scoring with detailed reasoning
"""

import hashlib
import uuid
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from schemas.resume import ResumeData, CareerPreferences
from schemas.job_requirements import JobRequirements
from schemas.responses import (
    CompanyMatch, CompanyInfo, MatchExplanation, SkillAlignment, 
    ExperienceAlignment, MatchConfidence, ResumeMatchResponse
)
from models import Recommendation, RecommendationLog, APIKey
from services.jobhelper_integration import JobHelperIntegrationService

# Import backend models for company data - handle gracefully
try:
    import sys
    import os
    backend_path = os.path.join(os.path.dirname(__file__), '..', '..', 'backend')
    if backend_path not in sys.path:
        sys.path.append(backend_path)
    
    # Import with a different name to avoid conflicts
    import models as backend_models
    PortfolioCompany = backend_models.PortfolioCompany
    CompanyFundingSnapshot = getattr(backend_models, 'CompanyFundingSnapshot', None)
    VCInvestment = getattr(backend_models, 'VCInvestment', None)
    HiringSignal = getattr(backend_models, 'HiringSignal', None)
except (ImportError, AttributeError):
    # Fallback if backend models not available
    PortfolioCompany = None
    CompanyFundingSnapshot = None
    VCInvestment = None
    HiringSignal = None


class RecommendationEngine:
    """
    Simplified recommendation engine that provides explainable job matching.
    
    This engine implements a basic but effective matching algorithm that:
    - Uses keyword overlap for skill matching
    - Maps experience years to levels (junior/mid/senior)
    - Filters by company stage preferences
    - Provides clear explanations for all matches
    """
    
    MODEL_VERSION = "1.0.0"
    
    # Experience level thresholds (in years)
    EXPERIENCE_THRESHOLDS = {
        "entry": (0, 1),
        "junior": (0, 2),
        "mid": (2, 5),
        "senior": (5, 10),
        "staff": (8, 15),
        "principal": (12, float('inf')),
        "executive": (15, float('inf'))
    }
    
    # Company stage mappings for filtering
    STAGE_MAPPINGS = {
        "pre-seed": ["pre-seed", "pre seed", "preseed"],
        "seed": ["seed", "seed round"],
        "series-a": ["series a", "series-a", "series_a", "a round"],
        "series-b": ["series b", "series-b", "series_b", "b round"],
        "series-c": ["series c", "series-c", "series_c", "c round"],
        "series-d": ["series d", "series-d", "series_d", "d round"],
        "series-e": ["series e", "series-e", "series_e", "e round"],
        "growth": ["growth", "growth stage", "late stage"],
        "ipo": ["ipo", "public offering", "going public"],
        "public": ["public", "publicly traded", "nasdaq", "nyse"]
    }

    def __init__(self, db: Session, api_key: APIKey):
        """
        Initialize the recommendation engine.
        
        Args:
            db: Database session
            api_key: API key for tracking and logging
        """
        self.db = db
        self.api_key = api_key
        self.integration_service = JobHelperIntegrationService(db)
        
    def match_resume_to_companies(
        self, 
        resume_data: ResumeData, 
        max_results: int = 20,
        min_score_threshold: float = 30.0
    ) -> ResumeMatchResponse:
        """
        Match a resume against companies in the database with caching.
        
        Args:
            resume_data: Structured resume data
            max_results: Maximum number of results to return
            min_score_threshold: Minimum match score threshold (0-100)
            
        Returns:
            ResumeMatchResponse with ranked company matches
        """
        from services.cache_service import cache_service
        
        start_time = datetime.now()
        
        # Create cache keys for input data
        resume_str = str(resume_data.dict())
        input_hash = hashlib.sha256(resume_str.encode()).hexdigest()[:16]
        
        preferences_hash = None
        if resume_data.preferences:
            prefs_str = str(resume_data.preferences.dict())
            preferences_hash = hashlib.sha256(prefs_str.encode()).hexdigest()[:16]
        
        # Try to get cached results first
        cached_results = cache_service.get_cached_recommendation_results(
            input_hash, preferences_hash
        )
        
        if cached_results:
            logger.info(f"Cache hit for resume matching - returning cached results")
            # Update processing time to reflect cache hit
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            cached_results["processing_time_ms"] = int(processing_time)
            cached_results["cache_hit"] = True
            
            # Convert cached results back to ResumeMatchResponse
            # This is a simplified approach - in production you'd want proper deserialization
            return ResumeMatchResponse(**cached_results)
        
        # Cache miss - perform matching
        logger.debug(f"Cache miss for resume matching - performing fresh calculation")
        
        # Use existing JobHelper matching logic for consistency
        jobhelper_matches = self.integration_service.generate_matches_using_existing_logic(
            resume_data, max_results * 2, min_score_threshold  # Get more results for filtering
        )
        
        # Convert JobHelper matches to external API format
        matches = []
        for jh_match in jobhelper_matches:
            match_result = self._convert_jobhelper_match_to_api_format(jh_match, resume_data)
            if match_result:
                matches.append(match_result)
        
        # Sort by score (descending) and limit results
        matches.sort(key=lambda x: x.explanation.overall_score, reverse=True)
        matches = matches[:max_results]
        
        # Assign ranks
        for i, match in enumerate(matches, 1):
            match.rank = i
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Create response
        response = ResumeMatchResponse(
            matches=matches,
            total_matches=len(matches),
            search_metadata={
                "skills_searched": [skill.name for skill in resume_data.skills],
                "experience_years": self._calculate_total_experience(resume_data),
                "preferences_applied": bool(resume_data.preferences),
                "min_score_threshold": min_score_threshold
            },
            processing_time_ms=int(processing_time),
            recommendation_model_version=self.MODEL_VERSION
        )
        
        # Cache the results for future requests
        cache_service.cache_recommendation_results(
            input_hash, 
            response.dict(),
            preferences_hash
        )
        
        # Log the request
        self._log_recommendation_request(
            request_type="resume_match",
            input_data=resume_data,
            results_count=len(matches),
            processing_time_ms=int(processing_time)
        )
        
        # Store individual recommendations for tracking
        for match in matches:
            self._store_recommendation(match, resume_data)
        
        return response
    
    def match_job_requirements_to_companies(
        self,
        job_requirements: JobRequirements
    ) -> ResumeMatchResponse:
        """
        Match job requirements against companies in the database with caching.
        
        Args:
            job_requirements: Structured job requirements
            
        Returns:
            ResumeMatchResponse with ranked company matches
        """
        from services.cache_service import cache_service
        
        start_time = datetime.now()
        
        # Create cache key for job requirements
        requirements_str = str(job_requirements.dict())
        search_query_hash = hashlib.sha256(requirements_str.encode()).hexdigest()[:16]
        
        # Try to get cached search results
        cached_results = cache_service.get_cached_search_results(search_query_hash)
        
        if cached_results:
            logger.info(f"Cache hit for job requirements search - returning cached results")
            processing_time = (datetime.now() - start_time).total_seconds() * 1000
            
            # Convert cached results back to response format
            # This is simplified - in production you'd want proper deserialization
            return ResumeMatchResponse(
                matches=cached_results.get("matches", []),
                total_matches=cached_results.get("total_matches", 0),
                search_metadata=cached_results.get("search_metadata", {}),
                processing_time_ms=int(processing_time),
                recommendation_model_version=self.MODEL_VERSION
            )
        
        # Cache miss - perform search
        logger.debug(f"Cache miss for job requirements search - performing fresh calculation")
        
        # Get companies filtered by requirements (with caching)
        companies = self._get_companies_for_job_search_cached(job_requirements)
        
        # Calculate matches for each company
        matches = []
        for company in companies:
            match_result = self._calculate_job_requirements_match(job_requirements, company)
            if match_result and match_result.explanation.overall_score >= job_requirements.min_match_score * 100:
                matches.append(match_result)
        
        # Sort by score and limit results
        matches.sort(key=lambda x: x.explanation.overall_score, reverse=True)
        matches = matches[:job_requirements.max_results]
        
        # Assign ranks
        for i, match in enumerate(matches, 1):
            match.rank = i
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Create response
        response = ResumeMatchResponse(
            matches=matches,
            total_matches=len(matches),
            search_metadata={
                "required_skills": [skill.name for skill in job_requirements.required_skills],
                "experience_level": job_requirements.experience_level,
                "company_stages": job_requirements.company_stages,
                "filters_applied": self._get_applied_filters(job_requirements)
            },
            processing_time_ms=int(processing_time),
            recommendation_model_version=self.MODEL_VERSION
        )
        
        # Cache the search results
        cache_service.cache_search_results(search_query_hash, response.dict())
        
        # Log the request
        self._log_recommendation_request(
            request_type="job_search",
            input_data=job_requirements,
            results_count=len(matches),
            processing_time_ms=int(processing_time)
        )
        
        return response
    
    def _get_companies_for_matching(self) -> List[Any]:
        """Get all companies available for matching."""
        if PortfolioCompany is None:
            return []
        
        return self.db.query(PortfolioCompany).filter(
            PortfolioCompany.description.isnot(None)
        ).all()
    
    def _get_companies_for_matching_cached(self) -> List[Any]:
        """
        Get all companies available for matching with caching support.
        
        This method attempts to use cached company data when available,
        falling back to database queries when necessary.
        """
        from services.cache_service import cache_service
        
        if PortfolioCompany is None:
            return []
        
        # Get all companies from database
        companies = self.db.query(PortfolioCompany).filter(
            PortfolioCompany.description.isnot(None)
        ).all()
        
        # Try to get cached data for each company
        cached_companies = []
        companies_to_cache = {}
        
        for company in companies:
            cached_data = cache_service.get_cached_company_data(company.id)
            if cached_data:
                # Use cached data - create a mock company object
                cached_company = type('CachedCompany', (), cached_data)()
                cached_companies.append(cached_company)
            else:
                # No cache - use original company and prepare for caching
                cached_companies.append(company)
                companies_to_cache[company.id] = {
                    'id': company.id,
                    'name': company.name,
                    'description': company.description,
                    'website_url': company.website_url,
                    'sector_primary': company.sector_primary,
                    'hq_city': company.hq_city,
                    'hq_country': company.hq_country
                }
        
        # Cache companies that weren't cached
        if companies_to_cache:
            cache_service.cache_multiple_companies(companies_to_cache)
            logger.debug(f"Cached {len(companies_to_cache)} companies for future requests")
        
        return cached_companies
    
    def _get_companies_for_job_search(self, job_requirements: JobRequirements) -> List[Any]:
        """Get companies filtered by job requirements."""
        if PortfolioCompany is None:
            return []
        
        query = self.db.query(PortfolioCompany).filter(
            PortfolioCompany.description.isnot(None)
        )
        
        # Filter by company stages if specified
        if job_requirements.company_stages:
            # This would need to join with funding data in a real implementation
            # For now, we'll do basic filtering in the matching logic
            pass
        
        # Filter by industries if specified
        if job_requirements.industries:
            industry_filters = []
            for industry in job_requirements.industries:
                industry_filters.append(
                    PortfolioCompany.sector_primary.ilike(f"%{industry}%")
                )
            if industry_filters:
                from sqlalchemy import or_
                query = query.filter(or_(*industry_filters))
        
        return query.all()
    
    def _get_companies_for_job_search_cached(self, job_requirements: JobRequirements) -> List[Any]:
        """
        Get companies filtered by job requirements with caching support.
        
        This method uses the same caching strategy as the general company matching
        but applies the job requirements filters.
        """
        from services.cache_service import cache_service
        
        if PortfolioCompany is None:
            return []
        
        # Get filtered companies from database
        companies = self._get_companies_for_job_search(job_requirements)
        
        # Try to get cached data for each company
        cached_companies = []
        companies_to_cache = {}
        
        for company in companies:
            cached_data = cache_service.get_cached_company_data(company.id)
            if cached_data:
                # Use cached data - create a mock company object
                cached_company = type('CachedCompany', (), cached_data)()
                cached_companies.append(cached_company)
            else:
                # No cache - use original company and prepare for caching
                cached_companies.append(company)
                companies_to_cache[company.id] = {
                    'id': company.id,
                    'name': company.name,
                    'description': company.description,
                    'website_url': company.website_url,
                    'sector_primary': company.sector_primary,
                    'hq_city': company.hq_city,
                    'hq_country': company.hq_country
                }
        
        # Cache companies that weren't cached
        if companies_to_cache:
            cache_service.cache_multiple_companies(companies_to_cache)
            logger.debug(f"Cached {len(companies_to_cache)} companies for job search")
        
        return cached_companies
    
    def _calculate_company_match(
        self, 
        resume_data: ResumeData, 
        company: Any
    ) -> Optional[CompanyMatch]:
        """
        Calculate match score between resume and company.
        
        Args:
            resume_data: Resume data to match
            company: Company to match against
            
        Returns:
            CompanyMatch object or None if no match
        """
        if not company.description:
            return None
        
        # Calculate skill matching
        skill_score, skill_alignments = self._calculate_skill_match(
            resume_data.skills, 
            company.description
        )
        
        # Calculate experience matching
        experience_score, experience_alignment = self._calculate_experience_match(
            resume_data, 
            company
        )
        
        # Calculate preference matching
        preference_score = self._calculate_preference_match(
            resume_data.preferences, 
            company
        )
        
        # Calculate overall score (weighted average)
        overall_score = (
            skill_score * 0.5 +           # Skills are most important
            experience_score * 0.3 +      # Experience is second
            preference_score * 0.2        # Preferences are least weighted
        )
        
        # Skip if score is too low
        if overall_score < 10:
            return None
        
        # Determine confidence level
        confidence = self._determine_confidence(overall_score, skill_alignments)
        
        # Generate strengths and concerns
        strengths, concerns = self._generate_match_insights(
            skill_alignments, 
            experience_alignment, 
            company
        )
        
        # Get hiring signals
        hiring_signals = self._get_hiring_signals(company)
        
        # Create company info
        company_info = self._create_company_info(company)
        
        # Create match explanation
        explanation = MatchExplanation(
            overall_score=round(overall_score, 1),
            confidence=confidence,
            skill_alignments=skill_alignments,
            experience_alignment=experience_alignment,
            skill_score=round(skill_score, 1),
            experience_score=round(experience_score, 1),
            preference_score=round(preference_score, 1),
            strengths=strengths,
            concerns=concerns,
            hiring_signals=hiring_signals,
            cultural_fit_indicators=self._get_cultural_fit_indicators(resume_data, company)
        )
        
        # Generate unique recommendation ID
        recommendation_id = f"rec_{uuid.uuid4().hex[:12]}"
        
        return CompanyMatch(
            recommendation_id=recommendation_id,
            company=company_info,
            explanation=explanation,
            rank=1  # Will be updated later during sorting
        )
    
    def _calculate_job_requirements_match(
        self,
        job_requirements: JobRequirements,
        company: Any
    ) -> Optional[CompanyMatch]:
        """
        Calculate match score between job requirements and company.
        
        This is similar to resume matching but focuses on requirements.
        """
        if not company.description:
            return None
        
        # Convert job requirements to resume-like format for matching
        # This is a simplified approach - in production, you'd have separate logic
        skill_score = 0
        skill_alignments = []
        
        for req_skill in job_requirements.required_skills:
            if req_skill.name.lower() in company.description.lower():
                match_strength = min(req_skill.importance / 3.0, 1.0)  # Normalize importance
                skill_score += 20 * match_strength
                
                skill_alignments.append(SkillAlignment(
                    skill_name=req_skill.name,
                    user_level="required",
                    required_level="any",
                    match_strength=match_strength,
                    explanation=f"Required skill {req_skill.name} found in company description"
                ))
        
        # Experience matching based on requirements
        experience_score = 50  # Default neutral score
        experience_alignment = None
        
        if job_requirements.experience_level:
            # Simple heuristic: assume company matches if they have job postings
            experience_alignment = ExperienceAlignment(
                user_years=job_requirements.min_years_experience or 0,
                required_years=None,
                level_match=True,
                explanation=f"Seeking {job_requirements.experience_level} level positions"
            )
            experience_score = 70
        
        # Company stage preference matching
        preference_score = self._calculate_stage_preference_match(
            job_requirements.company_stages,
            company
        )
        
        # Calculate overall score
        overall_score = (
            min(skill_score, 100) * 0.6 +     # Skills most important for job search
            experience_score * 0.2 +          # Experience matching
            preference_score * 0.2            # Stage/preference matching
        )
        
        if overall_score < 20:
            return None
        
        # Create response similar to resume matching
        confidence = self._determine_confidence(overall_score, skill_alignments)
        
        company_info = self._create_company_info(company)
        
        explanation = MatchExplanation(
            overall_score=round(overall_score, 1),
            confidence=confidence,
            skill_alignments=skill_alignments,
            experience_alignment=experience_alignment,
            skill_score=round(min(skill_score, 100), 1),
            experience_score=round(experience_score, 1),
            preference_score=round(preference_score, 1),
            strengths=[f"Matches {len(skill_alignments)} required skills"],
            concerns=[],
            hiring_signals=self._get_hiring_signals(company),
            cultural_fit_indicators=[]
        )
        
        recommendation_id = f"rec_{uuid.uuid4().hex[:12]}"
        
        return CompanyMatch(
            recommendation_id=recommendation_id,
            company=company_info,
            explanation=explanation,
            rank=1  # Will be updated later during sorting
        )
    
    def _calculate_skill_match(
        self, 
        resume_skills: List[Any], 
        company_description: str
    ) -> Tuple[float, List[SkillAlignment]]:
        """
        Calculate skill matching score using keyword overlap.
        
        This implements the core matching logic similar to the existing
        JobHelper system but with more detailed explanations.
        """
        if not company_description:
            return 0.0, []
        
        description_lower = company_description.lower()
        skill_alignments = []
        total_score = 0
        
        for skill in resume_skills:
            skill_name_lower = skill.name.lower()
            
            # Check for exact skill name match
            if skill_name_lower in description_lower:
                # Calculate match strength based on skill level
                level_multiplier = {
                    "beginner": 0.6,
                    "intermediate": 0.8,
                    "advanced": 1.0,
                    "expert": 1.2
                }.get(skill.level, 0.8)
                
                match_strength = min(level_multiplier, 1.0)
                skill_score = 15 * match_strength  # Base score per skill match
                total_score += skill_score
                
                # Create detailed explanation
                explanation = f"{skill.level.title()} {skill.name} skill matches company description"
                if skill.years_experience:
                    explanation += f" ({skill.years_experience} years experience)"
                
                skill_alignments.append(SkillAlignment(
                    skill_name=skill.name,
                    user_level=skill.level,
                    required_level="any",  # We don't know required level from description
                    match_strength=match_strength,
                    explanation=explanation
                ))
        
        # Cap the total skill score at 100
        return min(total_score, 100), skill_alignments
    
    def _calculate_experience_match(
        self, 
        resume_data: ResumeData, 
        company: Any
    ) -> Tuple[float, Optional[ExperienceAlignment]]:
        """
        Calculate experience level matching based on years of experience.
        
        Maps total years to experience levels (junior/mid/senior) and
        provides scoring based on alignment.
        """
        total_years = self._calculate_total_experience(resume_data)
        user_level = self._map_years_to_level(total_years)
        
        # For now, we assume most companies are looking for mid to senior level
        # In a real implementation, this would be based on job postings or company data
        if user_level in ["senior", "staff", "principal"]:
            score = 85
            explanation = f"{total_years} years experience aligns with {user_level} level positions"
            level_match = True
        elif user_level == "mid":
            score = 75
            explanation = f"{total_years} years experience suitable for mid-level positions"
            level_match = True
        elif user_level == "junior":
            score = 60
            explanation = f"{total_years} years experience suitable for junior positions"
            level_match = True
        else:  # entry level
            score = 45
            explanation = f"{total_years} years experience - entry level candidate"
            level_match = False
        
        experience_alignment = ExperienceAlignment(
            user_years=total_years,
            required_years=None,  # We don't have specific requirements
            level_match=level_match,
            explanation=explanation
        )
        
        return score, experience_alignment
    
    def _calculate_preference_match(
        self, 
        preferences: Optional[CareerPreferences], 
        company: Any
    ) -> float:
        """
        Calculate how well company matches user preferences.
        
        This includes company stage, industry, remote work, etc.
        """
        if not preferences:
            return 50  # Neutral score if no preferences
        
        score = 50  # Start with neutral
        
        # Company stage matching
        if preferences.company_stage:
            stage_match = self._check_company_stage_match(preferences.company_stage, company)
            if stage_match:
                score += 20
        
        # Industry matching
        if preferences.industry_preferences and company.sector_primary:
            for industry in preferences.industry_preferences:
                if industry.lower() in company.sector_primary.lower():
                    score += 15
                    break
        
        # Remote work preference
        if preferences.remote_work is not None:
            # This would need actual remote policy data
            # For now, assume some companies support remote
            if preferences.remote_work:
                score += 10  # Slight bonus for remote preference
        
        return min(score, 100)
    
    def _calculate_stage_preference_match(
        self,
        preferred_stages: List[str],
        company: Any
    ) -> float:
        """Calculate company stage preference matching for job requirements."""
        if not preferred_stages:
            return 50  # Neutral if no preference
        
        # Get company's current stage
        company_stage = self._get_company_stage(company)
        
        if company_stage and company_stage.lower() in [s.lower() for s in preferred_stages]:
            return 80
        
        return 30  # Lower score if stage doesn't match
    
    def _calculate_total_experience(self, resume_data: ResumeData) -> float:
        """
        Calculate total years of experience from resume data.
        
        This is a simplified calculation that sums up experience entries.
        In practice, you'd need more sophisticated parsing of duration strings.
        """
        total_years = 0
        
        for exp in resume_data.experience:
            # Simple heuristic: extract numbers from duration string
            duration_str = exp.duration.lower()
            
            # Look for year patterns
            if "year" in duration_str:
                # Extract first number before "year"
                import re
                year_match = re.search(r'(\d+(?:\.\d+)?)\s*year', duration_str)
                if year_match:
                    total_years += float(year_match.group(1))
            elif "month" in duration_str:
                # Convert months to years
                month_match = re.search(r'(\d+(?:\.\d+)?)\s*month', duration_str)
                if month_match:
                    total_years += float(month_match.group(1)) / 12
            else:
                # Fallback: assume 2 years per job if no clear duration
                total_years += 2
        
        return round(total_years, 1)
    
    def _map_years_to_level(self, years: float) -> str:
        """Map years of experience to experience level."""
        for level, (min_years, max_years) in self.EXPERIENCE_THRESHOLDS.items():
            if min_years <= years < max_years:
                return level
        return "senior"  # Default for high experience
    
    def _check_company_stage_match(self, preferred_stages: List[str], company: Any) -> bool:
        """Check if company stage matches user preferences."""
        company_stage = self._get_company_stage(company)
        if not company_stage:
            return False
        
        # Check against preferred stages
        for pref_stage in preferred_stages:
            if pref_stage.lower() in self.STAGE_MAPPINGS:
                stage_variants = self.STAGE_MAPPINGS[pref_stage.lower()]
                if any(variant in company_stage.lower() for variant in stage_variants):
                    return True
        
        return False
    
    def _get_company_stage(self, company: Any) -> Optional[str]:
        """Get company's current funding stage."""
        # This would query the funding snapshots in a real implementation
        # For now, return a placeholder
        if hasattr(company, 'funding_snapshots') and company.funding_snapshots:
            latest_funding = max(company.funding_snapshots, 
                               key=lambda x: x.latest_round_date or datetime.min)
            return latest_funding.latest_round_type
        return None
    
    def _determine_confidence(self, score: float, skill_alignments: List[SkillAlignment]) -> MatchConfidence:
        """Determine confidence level based on score and match quality."""
        if score >= 80 and len(skill_alignments) >= 3:
            return MatchConfidence.VERY_HIGH
        elif score >= 70 and len(skill_alignments) >= 2:
            return MatchConfidence.HIGH
        elif score >= 50:
            return MatchConfidence.MEDIUM
        else:
            return MatchConfidence.LOW
    
    def _generate_match_insights(
        self,
        skill_alignments: List[SkillAlignment],
        experience_alignment: Optional[ExperienceAlignment],
        company: Any
    ) -> Tuple[List[str], List[str]]:
        """Generate strengths and concerns for the match."""
        strengths = []
        concerns = []
        
        # Skill-based strengths
        if len(skill_alignments) >= 3:
            strengths.append(f"Strong technical alignment with {len(skill_alignments)} matching skills")
        elif len(skill_alignments) >= 1:
            strengths.append(f"Good skill match with {len(skill_alignments)} relevant skills")
        
        # Experience-based insights
        if experience_alignment and experience_alignment.level_match:
            strengths.append("Experience level matches typical requirements")
        elif experience_alignment and experience_alignment.user_years < 2:
            concerns.append("Limited professional experience for most roles")
        
        # Company-specific insights
        company_stage = self._get_company_stage(company)
        if company_stage and "seed" in company_stage.lower():
            concerns.append("Early-stage company with higher risk/reward profile")
        
        return strengths, concerns
    
    def _get_hiring_signals(self, company: Any) -> List[str]:
        """Get recent hiring signals for the company."""
        signals = []
        
        # This would query actual hiring signals in a real implementation
        if hasattr(company, 'hiring_signals') and company.hiring_signals:
            for signal in company.hiring_signals[-3:]:  # Last 3 signals
                signals.append(signal.description)
        
        # Fallback signals based on company data
        if hasattr(company, 'job_postings') and company.job_postings:
            active_postings = [jp for jp in company.job_postings if jp.is_active]
            if len(active_postings) > 0:
                signals.append(f"Currently has {len(active_postings)} active job postings")
        
        return signals
    
    def _get_cultural_fit_indicators(self, resume_data: ResumeData, company: Any) -> List[str]:
        """Get cultural fit indicators based on preferences and company info."""
        indicators = []
        
        if resume_data.preferences and resume_data.preferences.remote_work:
            indicators.append("Remote work preference noted")
        
        # Add more cultural fit logic based on company data
        if company.sector_primary:
            indicators.append(f"Industry alignment: {company.sector_primary}")
        
        return indicators
    
    def _create_company_info(self, company: Any) -> CompanyInfo:
        """Create CompanyInfo object from company data."""
        # Get latest funding stage
        stage = self._get_company_stage(company)
        
        return CompanyInfo(
            id=company.id,
            name=company.name,
            description=company.description,
            website=company.website_url,
            industry=company.sector_primary,
            stage=stage,
            size=None,  # Would need employee count data
            location=f"{company.hq_city}, {company.hq_country}" if company.hq_city else None,
            remote_policy=None  # Would need remote policy data
        )
    
    def _get_applied_filters(self, job_requirements: JobRequirements) -> List[str]:
        """Get list of filters applied during job search."""
        filters = []
        
        if job_requirements.company_stages:
            filters.append("company_stage")
        if job_requirements.industries:
            filters.append("industry")
        if job_requirements.experience_level:
            filters.append("experience_level")
        if job_requirements.location_preferences:
            filters.append("location")
        
        return filters
    
    def _log_recommendation_request(
        self,
        request_type: str,
        input_data: Any,
        results_count: int,
        processing_time_ms: int
    ):
        """Log recommendation request for analytics."""
        # Create hash of input data for privacy
        input_str = str(input_data.dict() if hasattr(input_data, 'dict') else input_data)
        input_hash = hashlib.sha256(input_str.encode()).hexdigest()[:16]
        
        log_entry = RecommendationLog(
            api_key_id=self.api_key.id,
            request_type=request_type,
            input_hash=input_hash,
            results_count=results_count,
            processing_time_ms=processing_time_ms,
            model_version=self.MODEL_VERSION,
            correlation_id=f"req_{uuid.uuid4().hex[:12]}"
        )
        
        self.db.add(log_entry)
        self.db.commit()
    
    def _store_recommendation(self, match: CompanyMatch, resume_data: ResumeData):
        """Store individual recommendation for tracking and learning."""
        # Create hash of resume data for privacy
        resume_str = str(resume_data.dict())
        resume_hash = hashlib.sha256(resume_str.encode()).hexdigest()[:16]
        
        recommendation = Recommendation(
            recommendation_id=match.recommendation_id,
            api_key_id=self.api_key.id,
            company_id=match.company.id,
            resume_hash=resume_hash,
            match_score=match.explanation.overall_score,
            explanation_factors={
                "skill_score": match.explanation.skill_score,
                "experience_score": match.explanation.experience_score,
                "preference_score": match.explanation.preference_score,
                "skill_alignments": [sa.dict() for sa in match.explanation.skill_alignments],
                "strengths": match.explanation.strengths,
                "concerns": match.explanation.concerns
            },
            model_version=self.MODEL_VERSION
        )
        
        self.db.add(recommendation)
        self.db.commit()
    
    def _convert_jobhelper_match_to_api_format(
        self, 
        jobhelper_match: Dict[str, Any], 
        resume_data: ResumeData
    ) -> Optional[CompanyMatch]:
        """
        Convert JobHelper match format to external API format.
        
        This method bridges the existing JobHelper matching results
        with the external API response format, ensuring consistency
        while providing the detailed explanations expected by external clients.
        """
        company = jobhelper_match["company"]
        score = jobhelper_match["score"]
        reasoning = jobhelper_match["reasoning"]
        match_factors = jobhelper_match.get("match_factors", {})
        
        # Create skill alignments from match factors
        skill_alignments = []
        skill_matches = match_factors.get("skill_matches", 0)
        
        # Extract skill matches from reasoning
        reasoning_parts = reasoning.split("; ")
        for part in reasoning_parts:
            if "Matches skill:" in part:
                skill_name = part.replace("Matches skill: ", "").strip()
                # Find the skill in resume data to get level
                user_skill = next((s for s in resume_data.skills if s.name.lower() == skill_name.lower()), None)
                user_level = user_skill.level if user_skill else "intermediate"
                
                skill_alignments.append(SkillAlignment(
                    skill_name=skill_name,
                    user_level=user_level,
                    required_level="any",
                    match_strength=0.8,  # Default strength for keyword matches
                    explanation=f"{user_level.title()} {skill_name} skill matches company description"
                ))
        
        # Calculate experience alignment
        total_years = self._calculate_total_experience(resume_data)
        user_level = self._map_years_to_level(total_years)
        
        experience_alignment = ExperienceAlignment(
            user_years=total_years,
            required_years=None,
            level_match=True,
            explanation=f"{total_years} years experience ({user_level} level)"
        )
        
        # Determine confidence based on score and factors
        confidence = self._determine_confidence_from_score(score, match_factors)
        
        # Generate strengths and concerns from JobHelper match
        strengths, concerns = self._generate_strengths_concerns_from_jobhelper_match(
            jobhelper_match, resume_data
        )
        
        # Get hiring signals
        hiring_signals = self._get_hiring_signals(company)
        
        # Create company info
        company_info = self._create_company_info(company)
        
        # Create match explanation
        explanation = MatchExplanation(
            overall_score=float(score),
            confidence=confidence,
            skill_alignments=skill_alignments,
            experience_alignment=experience_alignment,
            skill_score=float(min(skill_matches * 10, 100)),  # Approximate skill score
            experience_score=70.0,  # Default experience score
            preference_score=float(max(0, score - skill_matches * 10 - 70)),  # Remaining score
            strengths=strengths,
            concerns=concerns,
            hiring_signals=hiring_signals,
            cultural_fit_indicators=self._get_cultural_fit_indicators(resume_data, company)
        )
        
        # Generate unique recommendation ID
        recommendation_id = f"rec_{uuid.uuid4().hex[:12]}"
        
        return CompanyMatch(
            recommendation_id=recommendation_id,
            company=company_info,
            explanation=explanation,
            rank=1  # Will be updated later during sorting
        )
    
    def _determine_confidence_from_score(
        self, 
        score: float, 
        match_factors: Dict[str, Any]
    ) -> MatchConfidence:
        """Determine confidence level from JobHelper match score and factors."""
        skill_matches = match_factors.get("skill_matches", 0)
        preference_matches = match_factors.get("preference_matches", 0)
        
        if score >= 80 and skill_matches >= 3:
            return MatchConfidence.VERY_HIGH
        elif score >= 60 and skill_matches >= 2:
            return MatchConfidence.HIGH
        elif score >= 40 or preference_matches > 0:
            return MatchConfidence.MEDIUM
        else:
            return MatchConfidence.LOW
    
    def _generate_strengths_concerns_from_jobhelper_match(
        self,
        jobhelper_match: Dict[str, Any],
        resume_data: ResumeData
    ) -> Tuple[List[str], List[str]]:
        """Generate strengths and concerns from JobHelper match data."""
        strengths = []
        concerns = []
        
        match_factors = jobhelper_match.get("match_factors", {})
        reasoning = jobhelper_match["reasoning"]
        
        # Skill-based strengths
        skill_matches = match_factors.get("skill_matches", 0)
        if skill_matches >= 3:
            strengths.append(f"Strong technical alignment with {skill_matches} matching skills")
        elif skill_matches >= 1:
            strengths.append(f"Good skill match with {skill_matches} relevant skills")
        else:
            concerns.append("Limited direct skill matches found")
        
        # Preference-based strengths
        if "Remote work friendly" in reasoning:
            strengths.append("Company supports remote work preferences")
        
        if "Matches preferred stage:" in reasoning:
            strengths.append("Company stage aligns with preferences")
        
        if "Matches industry:" in reasoning:
            strengths.append("Industry alignment with career preferences")
        
        # Hiring signal strengths
        if match_factors.get("hiring_signals"):
            strengths.append("Active hiring signals detected")
        
        # Experience-based insights
        total_years = self._calculate_total_experience(resume_data)
        if total_years < 2:
            concerns.append("Limited professional experience for most roles")
        
        return strengths, concerns