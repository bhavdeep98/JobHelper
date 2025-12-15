"""
Integration tests for JobHelper system integration.

These tests validate that the external API correctly integrates with
the existing JobHelper system, ensuring data consistency and proper
reuse of existing matching logic.
"""

import pytest
import sys
import os
from unittest.mock import Mock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# Add paths for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.append(os.path.dirname(__file__))

from services.jobhelper_integration import JobHelperIntegrationService
from schemas.resume import ResumeData, Skill, Experience, CareerPreferences, SalaryRange
from database import Base

# Test database setup
TEST_DATABASE_URL = "sqlite:///./test_integration.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture
def db_session():
    """Create a test database session."""
    Base.metadata.create_all(bind=test_engine)
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def sample_resume_data():
    """Create sample resume data for testing."""
    return ResumeData(
        name="John Doe",
        email="john.doe@example.com",
        phone="+1-555-0123",
        location="San Francisco, CA",
        skills=[
            Skill(name="Python", level="advanced", years_experience=5),
            Skill(name="React", level="intermediate", years_experience=3),
            Skill(name="Machine Learning", level="intermediate", years_experience=2)
        ],
        experience=[
            Experience(
                title="Senior Software Engineer",
                company="TechCorp",
                duration="3 years",
                description="Led development of ML-powered features",
                technologies=["Python", "React", "TensorFlow"],
                achievements=["Improved model accuracy by 25%"]
            ),
            Experience(
                title="Software Engineer",
                company="StartupXYZ",
                duration="2 years",
                description="Full-stack development",
                technologies=["Python", "JavaScript", "PostgreSQL"]
            )
        ],
        preferences=CareerPreferences(
            remote_work=True,
            company_stage=["series-a", "series-b"],
            industry_preferences=["AI/ML", "SaaS"],
            role_types=["Engineering", "Technical Lead"],
            salary_range=SalaryRange(min=120000, max=180000, currency="USD")
        )
    )


@pytest.fixture
def mock_portfolio_company():
    """Create a mock PortfolioCompany for testing."""
    company = Mock()
    company.id = 1
    company.name = "AI Startup Inc"
    company.description = "Building the future of machine learning and artificial intelligence with Python and React"
    company.website_url = "https://aistartup.com"
    company.sector_primary = "AI/ML"
    company.hq_city = "San Francisco"
    company.hq_country = "USA"
    company.updated_at = datetime.now()
    return company


class TestJobHelperIntegrationService:
    """Test the JobHelper integration service."""
    
    def test_adapt_resume_to_user_format(self, db_session, sample_resume_data):
        """Test conversion of external resume format to internal user format."""
        service = JobHelperIntegrationService(db_session)
        
        user_data = service.adapt_resume_to_user_format(sample_resume_data)
        
        # Verify basic fields
        assert user_data["email"] == "john.doe@example.com"
        assert user_data["name"] == "John Doe"
        assert "Senior Software Engineer" in user_data["bio"]
        
        # Verify skills conversion
        assert user_data["skills"] == ["Python", "React", "Machine Learning"]
        
        # Verify preferences conversion
        prefs = user_data["preferences"]
        assert prefs["remote"] == True
        assert prefs["company_stage"] == ["series-a", "series-b"]
        assert prefs["industries"] == ["ai/ml", "saas"]  # Case is normalized in the service
        assert prefs["salary_range"]["min"] == 120000
    
    @patch('services.jobhelper_integration.PortfolioCompany')
    def test_generate_matches_using_existing_logic(self, mock_portfolio_company_class, db_session, sample_resume_data):
        """Test that existing JobHelper matching logic is properly reused."""
        # Setup mock company
        mock_company = Mock()
        mock_company.id = 1
        mock_company.name = "AI Startup Inc"
        mock_company.description = "Building ML solutions with Python and React. Series A funded startup."
        mock_company.sector_primary = "AI/ML"
        
        # Mock database query
        mock_query = Mock()
        mock_query.all.return_value = [mock_company]
        db_session.query = Mock(return_value=mock_query)
        
        service = JobHelperIntegrationService(db_session)
        
        matches = service.generate_matches_using_existing_logic(sample_resume_data)
        
        # Verify matches were generated
        assert len(matches) > 0
        
        match = matches[0]
        assert match["company"] == mock_company
        assert match["score"] > 0
        assert "Python" in match["reasoning"] or "React" in match["reasoning"]
        
        # Verify match factors
        factors = match["match_factors"]
        assert "skill_matches" in factors
        assert "preference_matches" in factors
        assert "hiring_signals" in factors
    
    def test_validate_data_consistency(self, db_session):
        """Test data consistency validation between systems."""
        service = JobHelperIntegrationService(db_session)
        
        # Mock some data
        with patch.object(db_session, 'query') as mock_query:
            mock_query.return_value.count.return_value = 100
            mock_query.return_value.filter.return_value.filter.return_value.count.return_value = 80
            
            results = service.validate_data_consistency()
        
        assert results["status"] in ["healthy", "warning", "error"]
        assert "checks" in results
        assert "company_count" in results["checks"]
    
    def test_get_company_enrichment_status(self, db_session, mock_portfolio_company):
        """Test company enrichment status checking."""
        service = JobHelperIntegrationService(db_session)
        
        # Mock database queries
        with patch.object(db_session, 'query') as mock_query:
            mock_query.return_value.filter.return_value.first.return_value = mock_portfolio_company
            
            status = service.get_company_enrichment_status(1)
        
        assert status["company_id"] == 1
        assert status["company_name"] == "AI Startup Inc"
        assert "has_description" in status
        assert "has_funding_data" in status
    
    def test_ensure_database_transaction_consistency(self, db_session):
        """Test database transaction consistency checking."""
        service = JobHelperIntegrationService(db_session)
        
        # Mock database execute
        mock_result = Mock()
        mock_result.fetchone.return_value = ("test_db", "test_user", "PostgreSQL 13.0")
        db_session.execute = Mock(return_value=mock_result)
        
        # Mock company count query
        with patch.object(db_session, 'query') as mock_query:
            mock_query.return_value.count.return_value = 50
            
            result = service.ensure_database_transaction_consistency()
        
        assert result == True


class TestIntegrationWithRecommendationEngine:
    """Test integration between JobHelper service and recommendation engine."""
    
    @patch('services.jobhelper_integration.PortfolioCompany')
    def test_recommendation_engine_uses_jobhelper_logic(self, mock_portfolio_company_class, db_session, sample_resume_data):
        """Test that recommendation engine properly uses JobHelper integration."""
        from services.recommendation_engine import RecommendationEngine
        from models import APIKey
        
        # Create mock API key
        api_key = Mock()
        api_key.id = 1
        api_key.client_name = "test_client"
        
        # Setup mock company
        mock_company = Mock()
        mock_company.id = 1
        mock_company.name = "ML Startup"
        mock_company.description = "Python machine learning startup"
        mock_company.sector_primary = "AI/ML"
        mock_company.hq_city = "SF"
        mock_company.hq_country = "USA"
        
        # Mock the integration service
        with patch('services.recommendation_engine.JobHelperIntegrationService') as mock_integration:
            mock_service = Mock()
            mock_service.generate_matches_using_existing_logic.return_value = [{
                "company": mock_company,
                "score": 75,
                "reasoning": "Matches skill: Python; Matches skill: Machine Learning",
                "match_factors": {
                    "skill_matches": 2,
                    "preference_matches": 1,
                    "hiring_signals": False
                }
            }]
            mock_integration.return_value = mock_service
            
            engine = RecommendationEngine(db_session, api_key)
            
            # Mock cache service import
            with patch('services.cache_service.cache_service') as mock_cache:
                mock_cache.get_cached_recommendation_results.return_value = None
                mock_cache.cache_recommendation_results.return_value = None
                
                response = engine.match_resume_to_companies(sample_resume_data)
        
        # Verify response structure
        assert response.total_matches > 0
        assert len(response.matches) > 0
        
        match = response.matches[0]
        assert match.company.name == "ML Startup"
        assert match.explanation.overall_score == 75
        assert len(match.explanation.skill_alignments) > 0


class TestDataConsistencyValidation:
    """Test data consistency between external API and main application."""
    
    def test_company_data_synchronization(self, db_session):
        """Test that company data is synchronized between systems."""
        service = JobHelperIntegrationService(db_session)
        
        # This would test actual data synchronization in a real environment
        # For now, we test the validation logic
        
        with patch.object(db_session, 'query') as mock_query:
            # Mock company queries
            mock_query.return_value.count.return_value = 100
            mock_query.return_value.filter.return_value.filter.return_value.count.return_value = 95
            
            validation = service.validate_data_consistency()
        
        assert validation["checks"]["company_count"] == 100
        assert validation["checks"]["companies_with_descriptions"] == 95
        assert validation["status"] == "healthy"
    
    def test_database_connection_consistency(self, db_session):
        """Test that both systems use the same database connection."""
        service = JobHelperIntegrationService(db_session)
        
        # Mock database info query
        mock_result = Mock()
        mock_result.fetchone.return_value = ("founder_platform", "api_user", "PostgreSQL 13.0")
        db_session.execute = Mock(return_value=mock_result)
        
        # Mock company access
        with patch.object(db_session, 'query') as mock_query:
            mock_query.return_value.count.return_value = 150
            
            consistency_check = service.ensure_database_transaction_consistency()
        
        assert consistency_check == True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])