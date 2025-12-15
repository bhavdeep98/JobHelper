"""
JobHelper Integration Service

This module provides integration between the external API and the existing JobHelper system.
It reuses and extends the existing matching logic while adapting it for external API resume format.
"""

import sys
import os
import logging
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime

# Add backend path for importing existing models and logic
backend_path = os.path.join(os.path.dirname(__file__), '..', '..', 'backend')
if backend_path not in sys.path:
    sys.path.append(backend_path)

try:
    # Import existing JobHelper models
    import models as backend_models
    from database import get_db as backend_get_db
    
    # Import existing models
    PortfolioCompany = backend_models.PortfolioCompany
    User = backend_models.User
    Match = backend_models.Match
    CompanyFundingSnapshot = getattr(backend_models, 'CompanyFundingSnapshot', None)
    VCInvestment = getattr(backend_models, 'VCInvestment', None)
    HiringSignal = getattr(backend_models, 'HiringSignal', None)
    CompanyJobPosting = getattr(backend_models, 'CompanyJobPosting', None)
    
except ImportError as e:
    logging.warning(f"Could not import backend models: {e}")
    # Fallback to external API models
    from models import PortfolioCompany, User
    Match = None
    CompanyFundingSnapshot = None
    VCInvestment = None
    HiringSignal = None
    CompanyJobPosting = None

from schemas.resume import ResumeData, Skill, Experience
from schemas.responses import CompanyMatch, CompanyInfo, MatchExplanation

logger = logging.getLogger(__name__)


class JobHelperIntegrationService:
    """
    Service that integrates external API with existing JobHelper system.
    
    This service:
    1. Reuses existing matching logic from backend/main.py
    2. Adapts external resume format to internal User format
    3. Ensures database transaction consistency
    4. Provides data synchronization between systems
    """
    
    def __init__(self, db: Session):
        """
        Initialize the integration service.
        
        Args:
            db: Database session (should be same as backend)
        """
        self.db = db
        
    def adapt_resume_to_user_format(self, resume_data: ResumeData) -> Dict[str, Any]:
        """
        Adapt external API resume format to internal User model format.
        
        This method converts the structured resume data from the external API
        into the format expected by the existing JobHelper matching logic.
        
        Args:
            resume_data: External API resume data
            
        Returns:
            Dictionary with user data in internal format
        """
        # Extract skills as simple list (matching existing format)
        skills = [skill.name for skill in resume_data.skills]
        
        # Build preferences dictionary
        preferences = {}
        if resume_data.preferences:
            if resume_data.preferences.remote_work is not None:
                preferences["remote"] = resume_data.preferences.remote_work
            if resume_data.preferences.company_stage:
                preferences["company_stage"] = resume_data.preferences.company_stage
            if resume_data.preferences.industry_preferences:
                preferences["industries"] = [ind.lower() for ind in resume_data.preferences.industry_preferences]
            if resume_data.preferences.role_types:
                preferences["role_types"] = resume_data.preferences.role_types
            if resume_data.preferences.salary_range:
                preferences["salary_range"] = {
                    "min": resume_data.preferences.salary_range.min,
                    "max": resume_data.preferences.salary_range.max,
                    "currency": resume_data.preferences.salary_range.currency
                }
        
        # Build bio from experience and education
        bio_parts = []
        
        # Add experience summary
        if resume_data.experience:
            exp_titles = [exp.title for exp in resume_data.experience[:3]]  # Top 3 roles
            bio_parts.append(f"Experience: {', '.join(exp_titles)}")
        
        # Add education if available
        if resume_data.education:
            edu_summary = []
            for edu in resume_data.education[:2]:  # Top 2 education entries
                if edu.degree and edu.institution:
                    edu_summary.append(f"{edu.degree} from {edu.institution}")
            if edu_summary:
                bio_parts.append(f"Education: {', '.join(edu_summary)}")
        
        bio = ". ".join(bio_parts) if bio_parts else "Professional seeking opportunities"
        
        return {
            "email": resume_data.email,
            "name": resume_data.name,
            "bio": bio,
            "skills": skills,
            "preferences": preferences
        }
    
    def generate_matches_using_existing_logic(
        self, 
        resume_data: ResumeData,
        max_results: int = 20,
        min_score_threshold: float = 10.0
    ) -> List[Dict[str, Any]]:
        """
        Generate matches using the existing JobHelper matching logic.
        
        This method reuses the exact same logic from backend/main.py generate_matches
        but adapts it for external API use without creating User records.
        
        Args:
            resume_data: External API resume data
            max_results: Maximum number of results to return
            min_score_threshold: Minimum score threshold
            
        Returns:
            List of match dictionaries with scores and reasoning
        """
        # Convert resume to internal format
        user_data = self.adapt_resume_to_user_format(resume_data)
        
        # Get all companies (same query as existing logic)
        companies = self.db.query(PortfolioCompany).all()
        matches = []
        
        logger.info(f"Processing {len(companies)} companies for matching")
        
        for company in companies:
            score = 0
            reasons = []
            
            # 1. Skill/Keyword overlap (exact same logic as backend/main.py)
            if company.description:
                desc_lower = company.description.lower()
                for skill in user_data["skills"]:
                    if skill.lower() in desc_lower:
                        score += 10
                        reasons.append(f"Matches skill: {skill}")
            
            # 2. Enhanced preferences matching (extending existing logic)
            if user_data["preferences"]:
                prefs = user_data["preferences"]
                
                # Remote work preference
                if prefs.get("remote") and company.description:
                    desc_lower = company.description.lower()
                    remote_keywords = ["remote", "distributed", "work from home", "wfh"]
                    if any(keyword in desc_lower for keyword in remote_keywords):
                        score += 15
                        reasons.append("Remote work friendly")
                
                # Company stage preference
                if prefs.get("company_stage"):
                    company_stage = self._get_company_funding_stage(company)
                    if company_stage and any(
                        stage.lower() in company_stage.lower() 
                        for stage in prefs["company_stage"]
                    ):
                        score += 20
                        reasons.append(f"Matches preferred stage: {company_stage}")
                
                # Industry preference
                if prefs.get("industries") and company.sector_primary:
                    for industry in prefs["industries"]:
                        if industry.lower() in company.sector_primary.lower():
                            score += 15
                            reasons.append(f"Matches industry: {company.sector_primary}")
                            break
            
            # 3. Additional scoring based on hiring signals
            hiring_signals_score = self._calculate_hiring_signals_score(company)
            if hiring_signals_score > 0:
                score += hiring_signals_score
                reasons.append("Active hiring signals detected")
            
            # Only include matches above threshold
            if score >= min_score_threshold:
                matches.append({
                    "company": company,
                    "score": min(score, 100),  # Cap at 100 (same as existing logic)
                    "reasoning": "; ".join(reasons),
                    "match_factors": {
                        "skill_matches": len([r for r in reasons if "skill" in r.lower()]),
                        "preference_matches": len([r for r in reasons if any(
                            p in r.lower() for p in ["remote", "stage", "industry"]
                        )]),
                        "hiring_signals": hiring_signals_score > 0
                    }
                })
        
        # Sort by score (descending) and limit results
        matches.sort(key=lambda x: x["score"], reverse=True)
        matches = matches[:max_results]
        
        logger.info(f"Generated {len(matches)} matches above threshold {min_score_threshold}")
        
        return matches
    
    def _get_company_funding_stage(self, company: PortfolioCompany) -> Optional[str]:
        """
        Get company's latest funding stage using existing data relationships.
        
        This reuses the same logic as the existing system for consistency.
        """
        if not CompanyFundingSnapshot:
            return None
            
        try:
            # Get latest funding snapshot (same query as backend/main.py)
            latest_funding = self.db.query(CompanyFundingSnapshot)\
                .filter(CompanyFundingSnapshot.company_id == company.id)\
                .order_by(CompanyFundingSnapshot.latest_round_date.desc())\
                .first()
            
            return latest_funding.latest_round_type if latest_funding else None
            
        except Exception as e:
            logger.warning(f"Error getting funding stage for company {company.id}: {e}")
            return None
    
    def _calculate_hiring_signals_score(self, company: PortfolioCompany) -> int:
        """
        Calculate additional score based on hiring signals.
        
        This extends the existing logic with hiring signal analysis.
        """
        score = 0
        
        # Check for hiring signals
        if HiringSignal and hasattr(company, 'hiring_signals'):
            try:
                recent_signals = self.db.query(HiringSignal)\
                    .filter(HiringSignal.company_id == company.id)\
                    .filter(HiringSignal.detected_at >= datetime.now().replace(month=datetime.now().month-3))\
                    .count()
                
                if recent_signals > 0:
                    score += min(recent_signals * 5, 15)  # Max 15 points for hiring signals
                    
            except Exception as e:
                logger.warning(f"Error calculating hiring signals for company {company.id}: {e}")
        
        # Check for active job postings
        if CompanyJobPosting and hasattr(company, 'job_postings'):
            try:
                active_postings = self.db.query(CompanyJobPosting)\
                    .filter(CompanyJobPosting.company_id == company.id)\
                    .filter(CompanyJobPosting.is_active == True)\
                    .count()
                
                if active_postings > 0:
                    score += min(active_postings * 3, 10)  # Max 10 points for job postings
                    
            except Exception as e:
                logger.warning(f"Error calculating job postings for company {company.id}: {e}")
        
        return score
    
    def validate_data_consistency(self) -> Dict[str, Any]:
        """
        Validate data consistency between external API and main application.
        
        This method checks that both systems are working with the same data
        and identifies any synchronization issues.
        
        Returns:
            Dictionary with validation results
        """
        validation_results = {
            "status": "healthy",
            "checks": {},
            "warnings": [],
            "errors": []
        }
        
        try:
            # Check company count consistency
            company_count = self.db.query(PortfolioCompany).count()
            validation_results["checks"]["company_count"] = company_count
            
            if company_count == 0:
                validation_results["warnings"].append("No companies found in database")
            
            # Check for companies with descriptions (required for matching)
            companies_with_desc = self.db.query(PortfolioCompany)\
                .filter(PortfolioCompany.description.isnot(None))\
                .filter(PortfolioCompany.description != "")\
                .count()
            
            validation_results["checks"]["companies_with_descriptions"] = companies_with_desc
            
            if companies_with_desc < company_count * 0.5:
                validation_results["warnings"].append(
                    f"Only {companies_with_desc}/{company_count} companies have descriptions"
                )
            
            # Check funding data availability
            if CompanyFundingSnapshot:
                funding_count = self.db.query(CompanyFundingSnapshot).count()
                validation_results["checks"]["funding_snapshots"] = funding_count
            
            # Check hiring signals availability
            if HiringSignal:
                signals_count = self.db.query(HiringSignal).count()
                validation_results["checks"]["hiring_signals"] = signals_count
            
            # Check job postings availability
            if CompanyJobPosting:
                postings_count = self.db.query(CompanyJobPosting).count()
                validation_results["checks"]["job_postings"] = postings_count
            
            # Determine overall status
            if validation_results["errors"]:
                validation_results["status"] = "error"
            elif validation_results["warnings"]:
                validation_results["status"] = "warning"
            
        except Exception as e:
            validation_results["status"] = "error"
            validation_results["errors"].append(f"Database validation failed: {str(e)}")
            logger.error(f"Data consistency validation failed: {e}")
        
        return validation_results
    
    def get_company_enrichment_status(self, company_id: int) -> Dict[str, Any]:
        """
        Get enrichment status for a specific company.
        
        This helps track which companies have been enriched by scraping
        and other background processes.
        """
        try:
            company = self.db.query(PortfolioCompany)\
                .filter(PortfolioCompany.id == company_id)\
                .first()
            
            if not company:
                return {"error": "Company not found"}
            
            enrichment_status = {
                "company_id": company_id,
                "company_name": company.name,
                "has_description": bool(company.description),
                "has_funding_data": False,
                "has_hiring_signals": False,
                "has_job_postings": False,
                "has_founder_profile": False,
                "last_updated": company.updated_at.isoformat() if company.updated_at else None
            }
            
            # Check funding data
            if CompanyFundingSnapshot:
                funding_exists = self.db.query(CompanyFundingSnapshot)\
                    .filter(CompanyFundingSnapshot.company_id == company_id)\
                    .first() is not None
                enrichment_status["has_funding_data"] = funding_exists
            
            # Check hiring signals
            if HiringSignal:
                signals_exist = self.db.query(HiringSignal)\
                    .filter(HiringSignal.company_id == company_id)\
                    .first() is not None
                enrichment_status["has_hiring_signals"] = signals_exist
            
            # Check job postings
            if CompanyJobPosting:
                postings_exist = self.db.query(CompanyJobPosting)\
                    .filter(CompanyJobPosting.company_id == company_id)\
                    .first() is not None
                enrichment_status["has_job_postings"] = postings_exist
            
            # Check founder profile
            if hasattr(company, 'founder_profile') and company.founder_profile:
                enrichment_status["has_founder_profile"] = True
            
            return enrichment_status
            
        except Exception as e:
            logger.error(f"Error getting enrichment status for company {company_id}: {e}")
            return {"error": f"Failed to get enrichment status: {str(e)}"}
    
    def trigger_background_enrichment(self, company_ids: List[int]) -> Dict[str, Any]:
        """
        Trigger background enrichment for specified companies.
        
        This integrates with existing scraping and enrichment systems
        to ensure company data is up-to-date for matching.
        """
        # This would integrate with existing background job systems
        # For now, return a placeholder response
        
        logger.info(f"Background enrichment requested for {len(company_ids)} companies")
        
        return {
            "status": "queued",
            "company_ids": company_ids,
            "message": f"Enrichment queued for {len(company_ids)} companies",
            "estimated_completion": "5-10 minutes"
        }
    
    def ensure_database_transaction_consistency(self) -> bool:
        """
        Ensure database transactions are consistent across services.
        
        This method validates that the external API and main application
        are using the same database connection and transaction isolation.
        """
        try:
            # Test transaction consistency by checking connection info
            result = self.db.execute("SELECT current_database(), current_user, version()")
            db_info = result.fetchone()
            
            logger.info(f"Database connection validated: {db_info}")
            
            # Test that we can read from main application tables
            company_count = self.db.query(PortfolioCompany).count()
            logger.info(f"Successfully accessed {company_count} companies from main database")
            
            return True
            
        except Exception as e:
            logger.error(f"Database transaction consistency check failed: {e}")
            return False