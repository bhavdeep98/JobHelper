"""
Test the recommendation engine implementation.

This test verifies that the basic recommendation engine functionality works
as expected with the simplified matching algorithm.
"""

import pytest
from unittest.mock import Mock, MagicMock
from datetime import datetime
from sqlalchemy.orm import Session

from services.recommendation_engine import RecommendationEngine
from schemas.resume import ResumeData, Skill, Experience, CareerPreferences
from schemas.job_requirements import JobRequirements, RequiredSkill
from models import APIKey


class MockCompany:
    """Mock company for testing"""
    def __init__(self, id, name, description, sector_primary=None, hq_city=None, hq_country=None):
        self.id = id
        self.name = name
        self.description = description
        self.website_url = f"https://{name.lower().replace(' ', '')}.com"
        self.sector_primary = sector_primary
        self.hq_city = hq_city
        self.hq_country = hq_country
        self.funding_snapshots = []
        self.hiring_signals = []
        self.job_postings = []


def create_test_resume():
    """Create a test resume for matching"""
    return ResumeData(
        name="John Doe",
        email="john.doe@example.com",
        skills=[
            Skill(name="Python", level="advanced", years_experience=5),
            Skill(name="React", level="intermediate", years_experience=3),
            Skill(name="Docker", level="intermediate", years_experience=2)
        ],
        experience=[
            Experience(
                title="Senior Software Engineer",
                company="TechCorp",
                duration="3 years",
                description="Led backend development using Python and Docker",
                technologies=["Python", "Docker", "PostgreSQL"]
            ),
            Experience(
                title="Software Engineer",
                company="StartupInc",
                duration="2 years",
                description="Full-stack development with React and Python",
                technologies=["React", "Python", "JavaScript"]
            )
        ],
        preferences=CareerPreferences(
            remote_work=True,
            company_stage=["series-a", "series-b"],
            industry_preferences=["fintech", "healthtech"]
        )
    )


def create_test_companies():
    """Create test companies for matching"""
    return [
        MockCompany(
            id=1,
            name="FinTech Solutions",
            description="We build financial technology solutions using Python, React, and modern cloud infrastructure. Looking for senior engineers with Docker experience.",
            sector_primary="Financial Technology",
            hq_city="San Francisco",
            hq_country="USA"
        ),
        MockCompany(
            id=2,
            name="HealthTech Innovations",
            description="Healthcare technology platform built with Java and Angular. We're revolutionizing patient care through innovative software solutions.",
            sector_primary="Healthcare Technology",
            hq_city="Boston",
            hq_country="USA"
        ),
        MockCompany(
            id=3,
            name="AI Analytics Corp",
            description="Advanced analytics platform using Python, machine learning, and React for data visualization. Seeking experienced Python developers.",
            sector_primary="Artificial Intelligence",
            hq_city="Seattle",
            hq_country="USA"
        )
    ]


def test_recommendation_engine_initialization():
    """Test that the recommendation engine initializes correctly"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    assert engine.db == mock_db
    assert engine.api_key == mock_api_key
    assert engine.MODEL_VERSION == "1.0.0"


def test_skill_matching():
    """Test the skill matching algorithm"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    # Test resume with Python and React skills
    resume = create_test_resume()
    
    # Company description that mentions Python and Docker
    company_description = "We build financial technology solutions using Python, React, and modern cloud infrastructure."
    
    score, alignments = engine._calculate_skill_match(resume.skills, company_description)
    
    # Should find matches for Python, React, and Docker
    assert score > 0
    assert len(alignments) >= 2  # At least Python and React should match
    
    # Check that skill names are correctly identified
    skill_names = [alignment.skill_name for alignment in alignments]
    assert "Python" in skill_names
    assert "React" in skill_names


def test_experience_calculation():
    """Test experience calculation from resume data"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    resume = create_test_resume()
    
    total_years = engine._calculate_total_experience(resume)
    
    # Should calculate approximately 5 years (3 + 2 from duration strings)
    assert total_years >= 4
    assert total_years <= 6


def test_experience_level_mapping():
    """Test mapping years to experience levels"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    # Test different experience levels
    assert engine._map_years_to_level(0.5) == "entry"
    assert engine._map_years_to_level(1.5) == "junior"
    assert engine._map_years_to_level(3.5) == "mid"
    assert engine._map_years_to_level(7) == "senior"
    assert engine._map_years_to_level(15) == "principal"


def test_company_match_calculation():
    """Test complete company matching calculation"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    resume = create_test_resume()
    companies = create_test_companies()
    
    # Test matching against the first company (FinTech with Python/React/Docker)
    match = engine._calculate_company_match(resume, companies[0])
    
    assert match is not None
    assert match.company.name == "FinTech Solutions"
    assert match.explanation.overall_score > 50  # Should be a good match
    assert len(match.explanation.skill_alignments) >= 2  # Multiple skill matches
    assert match.recommendation_id.startswith("rec_")


def test_no_match_for_poor_alignment():
    """Test that poor matches are filtered out"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    resume = create_test_resume()
    
    # Create a company with no skill overlap
    poor_match_company = MockCompany(
        id=99,
        name="Unrelated Corp",
        description="We specialize in COBOL mainframe development and legacy system maintenance.",
        sector_primary="Legacy Systems"
    )
    
    match = engine._calculate_company_match(resume, poor_match_company)
    
    # Should return a low score due to no skill alignment (but not None due to experience/preference scores)
    assert match is None or match.explanation.overall_score < 50
    # Should have no skill alignments
    if match:
        assert len(match.explanation.skill_alignments) == 0


def test_confidence_determination():
    """Test confidence level determination"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    from schemas.responses import SkillAlignment, MatchConfidence
    
    # High score with many alignments should be very high confidence
    many_alignments = [
        SkillAlignment(skill_name="Python", user_level="advanced", match_strength=0.9, explanation="test"),
        SkillAlignment(skill_name="React", user_level="intermediate", match_strength=0.8, explanation="test"),
        SkillAlignment(skill_name="Docker", user_level="intermediate", match_strength=0.7, explanation="test")
    ]
    
    confidence = engine._determine_confidence(85, many_alignments)
    assert confidence == MatchConfidence.VERY_HIGH
    
    # Lower score should be lower confidence
    confidence = engine._determine_confidence(45, [])
    assert confidence == MatchConfidence.LOW


def test_job_requirements_matching():
    """Test job requirements matching functionality"""
    mock_db = Mock(spec=Session)
    mock_api_key = Mock(spec=APIKey)
    mock_api_key.id = 1
    
    # Mock the database query
    mock_db.query.return_value.filter.return_value.all.return_value = create_test_companies()
    
    engine = RecommendationEngine(mock_db, mock_api_key)
    
    job_requirements = JobRequirements(
        required_skills=[
            RequiredSkill(name="Python", importance=3.0, min_years=3),
            RequiredSkill(name="React", importance=2.0, min_years=2)
        ],
        experience_level="senior",
        company_stages=["series-a", "series-b"],
        industries=["fintech"],
        max_results=10,
        min_match_score=0.3
    )
    
    # Mock the _get_companies_for_job_search method
    engine._get_companies_for_job_search = Mock(return_value=create_test_companies())
    
    # Mock logging methods
    engine._log_recommendation_request = Mock()
    
    response = engine.match_job_requirements_to_companies(job_requirements)
    
    assert isinstance(response.matches, list)
    assert response.total_matches >= 0
    assert response.recommendation_model_version == "1.0.0"
    assert "required_skills" in response.search_metadata


if __name__ == "__main__":
    # Run basic tests
    test_recommendation_engine_initialization()
    test_skill_matching()
    test_experience_calculation()
    test_experience_level_mapping()
    test_company_match_calculation()
    test_no_match_for_poor_alignment()
    test_confidence_determination()
    test_job_requirements_matching()
    
    print("All recommendation engine tests passed!")