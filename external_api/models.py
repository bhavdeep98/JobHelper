from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

# Import existing models from the main backend
import sys
import os
import logging

logger = logging.getLogger(__name__)

# Add backend path for importing existing models
backend_path = os.path.join(os.path.dirname(__file__), '..', 'backend')
if backend_path not in sys.path:
    sys.path.append(backend_path)

# Define minimal fallback models for external API
# These will be overridden by backend models if available
class PortfolioCompany(Base):
    __tablename__ = "portfolio_company"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text)
    website_url = Column(String)
    sector_primary = Column(String)
    hq_city = Column(String)
    hq_country = Column(String)
    
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    name = Column(String)

# Try to import and override with backend models if available
try:
    # Import backend models and override if successful
    import models as backend_models
    
    # Override with backend models for consistency
    if hasattr(backend_models, 'PortfolioCompany'):
        PortfolioCompany = backend_models.PortfolioCompany
        logger.info("Using backend PortfolioCompany model")
    
    if hasattr(backend_models, 'User'):
        User = backend_models.User
        logger.info("Using backend User model")
        
    # Import additional models that might be needed
    Match = getattr(backend_models, 'Match', None)
    CompanyFundingSnapshot = getattr(backend_models, 'CompanyFundingSnapshot', None)
    VCInvestment = getattr(backend_models, 'VCInvestment', None)
    HiringSignal = getattr(backend_models, 'HiringSignal', None)
    CompanyJobPosting = getattr(backend_models, 'CompanyJobPosting', None)
    
except (ImportError, AttributeError) as e:
    logger.warning(f"Could not import backend models, using fallback models: {e}")
    # Use fallback models defined above
    Match = None
    CompanyFundingSnapshot = None
    VCInvestment = None
    HiringSignal = None
    CompanyJobPosting = None

class APIKey(Base):
    """API keys for external client authentication and rate limiting"""
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    key_hash = Column(String, unique=True, index=True, nullable=False)
    client_name = Column(String, nullable=False)
    tier = Column(String, default="standard")  # standard, premium, enterprise
    rate_limit_per_minute = Column(Integer, default=100)
    rate_limit_per_hour = Column(Integer, default=1000)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_used_at = Column(DateTime(timezone=True))
    
    # Relationships
    recommendation_logs = relationship("RecommendationLog", back_populates="api_key")
    recommendations = relationship("Recommendation", back_populates="api_key")

class RecommendationLog(Base):
    """Logging and analytics for API requests"""
    __tablename__ = "recommendation_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    api_key_id = Column(Integer, ForeignKey("api_keys.id"), nullable=False)
    request_type = Column(String, nullable=False)  # resume_match, job_search
    input_hash = Column(String, nullable=False)  # Hash of input data for privacy
    results_count = Column(Integer, default=0)
    processing_time_ms = Column(Integer)
    model_version = Column(String, default="1.0")
    correlation_id = Column(String)  # For request tracing
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    api_key = relationship("APIKey", back_populates="recommendation_logs")

class Recommendation(Base):
    """Individual recommendations for tracking and learning"""
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    recommendation_id = Column(String, unique=True, index=True, nullable=False)
    api_key_id = Column(Integer, ForeignKey("api_keys.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"), nullable=False)
    resume_hash = Column(String, nullable=False)  # Hash of resume data for privacy
    match_score = Column(Float, nullable=False)
    explanation_factors = Column(JSON, nullable=False)  # Detailed match reasoning
    model_version = Column(String, default="1.0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    api_key = relationship("APIKey", back_populates="recommendations")
    company = relationship("PortfolioCompany")
    feedback = relationship("RecommendationFeedback", back_populates="recommendation", uselist=False)

class RecommendationFeedback(Base):
    """User feedback on recommendations for learning system"""
    __tablename__ = "recommendation_feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    recommendation_id = Column(String, ForeignKey("recommendations.recommendation_id"), nullable=False)
    user_decision = Column(String, nullable=False)  # accepted, rejected, applied, interested, not_interested
    additional_context = Column(Text)  # Optional context for rejection reasons
    feedback_received_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    recommendation = relationship("Recommendation", back_populates="feedback")

class ModelParameters(Base):
    """Learning model parameters for continuous improvement"""
    __tablename__ = "model_parameters"
    
    id = Column(Integer, primary_key=True, index=True)
    parameter_name = Column(String, nullable=False)
    parameter_value = Column(JSON, nullable=False)
    model_version = Column(String, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())