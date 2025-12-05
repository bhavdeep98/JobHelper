from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

class VCFirm(Base):
    __tablename__ = "vc_firm"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    slug = Column(String, unique=True, index=True)
    website = Column(String)
    hq_country = Column(String)
    hq_city = Column(String)
    
    investments = relationship("VCInvestment", back_populates="vc_firm")

class PortfolioCompany(Base):
    __tablename__ = "portfolio_company"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    website_url = Column(String)
    description = Column(Text)
    hq_country = Column(String)
    hq_city = Column(String)
    sector_primary = Column(String)
    sector_secondary = Column(String)
    founded_year = Column(Integer)
    is_us_company = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    investments = relationship("VCInvestment", back_populates="company")
    funding_snapshots = relationship("CompanyFundingSnapshot", back_populates="company")
    careers = relationship("CompanyCareers", back_populates="company", uselist=False)
    job_postings = relationship("CompanyJobPosting", back_populates="company")
    founder_profile = relationship("FounderProfile", back_populates="company", uselist=False)
    company_insight = relationship("CompanyInsight", back_populates="company", uselist=False)
    hiring_signals = relationship("HiringSignal", back_populates="company")
    apprenticeship_score = relationship("ApprenticeshipScore", back_populates="company", uselist=False)
    application = relationship("CompanyApplication", back_populates="company", uselist=False)
    
    # New fields for Matching Platform
    is_claimed = Column(Boolean, default=False)
    embedding = Column(JSON) # Vector embedding of description/vision
    
    company_users = relationship("CompanyUser", back_populates="company")
    matches = relationship("Match", back_populates="company")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    name = Column(String)
    bio = Column(Text)
    skills = Column(JSON) # List of skills
    preferences = Column(JSON) # Remote, Role, Stage preferences
    embedding = Column(JSON) # Vector embedding of bio/skills
    
    # Personal Space Fields
    portfolio_url = Column(String)
    resume_url = Column(String)
    custom_content = Column(Text) # User's custom "static page" content
    theme = Column(String, default="modern") # modern, cyberpunk, minimalist
    scraped_data = Column(Text) # Content scraped from portfolio
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    matches = relationship("Match", back_populates="user")

class CompanyUser(Base):
    __tablename__ = "company_users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    company = relationship("PortfolioCompany", back_populates="company_users")

class Match(Base):
    __tablename__ = "matches"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    score = Column(Float) # 0-100
    reasoning = Column(Text)
    status = Column(String, default="pending") # pending, accepted, rejected
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="matches")
    company = relationship("PortfolioCompany", back_populates="matches")

class VCInvestment(Base):
    __tablename__ = "vc_investment"
    id = Column(Integer, primary_key=True, index=True)
    vc_firm_id = Column(Integer, ForeignKey("vc_firm.id"))
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    first_invested_year = Column(Integer)
    first_invested_stage = Column(String)
    rounds = Column(JSON) # Array of known round metadata

    vc_firm = relationship("VCFirm", back_populates="investments")
    company = relationship("PortfolioCompany", back_populates="investments")

class CompanyFundingSnapshot(Base):
    __tablename__ = "company_funding_snapshot"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    total_funding_usd = Column(Float)
    latest_round_type = Column(String)
    latest_round_date = Column(DateTime)
    valuation_usd = Column(Float)
    source = Column(String)
    snapshot_date = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("PortfolioCompany", back_populates="funding_snapshots")

class CompanyCareers(Base):
    __tablename__ = "company_careers"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    careers_url = Column(String)
    last_checked_at = Column(DateTime(timezone=True))
    status = Column(String) # ok, broken, unknown

    company = relationship("PortfolioCompany", back_populates="careers")

class CompanyJobPosting(Base):
    __tablename__ = "company_job_posting"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    title = Column(String)
    url = Column(String)
    location = Column(String)
    posted_date = Column(DateTime(timezone=True))
    
    # Application tracking
    applied = Column(Boolean, default=False)
    applied_at = Column(DateTime(timezone=True))
    application_url = Column(String)
    application_notes = Column(Text)
    employment_type = Column(String)
    source = Column(String)
    first_seen_at = Column(DateTime(timezone=True), server_default=func.now())
    last_seen_at = Column(DateTime(timezone=True))
    is_active = Column(Boolean, default=True)

    company = relationship("PortfolioCompany", back_populates="job_postings")

class FounderProfile(Base):
    __tablename__ = "founder_profile"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    founder_name = Column(String)
    role = Column(String)
    background_summary = Column(Text)
    thinking_patterns = Column(JSON) # Extracted by LLM
    social_links = Column(JSON) # LinkedIn, Twitter, Blog

    company = relationship("PortfolioCompany", back_populates="founder_profile")

class CompanyInsight(Base):
    __tablename__ = "company_insight"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    business_model_analysis = Column(Text)
    strategy_summary = Column(Text)
    key_risks = Column(Text)
    moats = Column(Text)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("PortfolioCompany", back_populates="company_insight")

class HiringSignal(Base):
    __tablename__ = "hiring_signal"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    signal_type = Column(String) # e.g., "Expansion", "Pivot"
    description = Column(String)
    confidence_score = Column(Float)
    detected_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("PortfolioCompany", back_populates="hiring_signals")

class CompanyApplication(Base):
    """Track user's application to a company"""
    __tablename__ = "company_application"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"), unique=True)
    
    # Application status workflow
    status = Column(String, default="interested")  # interested, reached_out, interviewing, applied, rejected, accepted
    
    # User notes and tracking
    notes = Column(Text)
    
    # Founder outreach
    founder_email_draft = Column(Text)
    founder_email_sent_at = Column(DateTime(timezone=True))
    
    # Application tracking
    applied_at = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    company = relationship("PortfolioCompany", back_populates="application")

class ApprenticeshipScore(Base):
    __tablename__ = "apprenticeship_score"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    score = Column(Float) # 0-100
    reasoning = Column(Text)
    calculated_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("PortfolioCompany", back_populates="apprenticeship_score")

class UserLearningLog(Base):
    __tablename__ = "user_learning_log"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"), nullable=True)
    title = Column(String)
    content = Column(Text)
    tags = Column(JSON) # List of strings
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    company = relationship("PortfolioCompany")
