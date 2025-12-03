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
    applications = relationship("UserApplication", back_populates="company")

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
    job_title = Column(String)
    location = Column(String)
    job_url = Column(String)
    department = Column(String)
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

class ApprenticeshipScore(Base):
    __tablename__ = "apprenticeship_score"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    score = Column(Float) # 0-100
    reasoning = Column(Text)
    calculated_at = Column(DateTime(timezone=True), server_default=func.now())

    company = relationship("PortfolioCompany", back_populates="apprenticeship_score")

class UserApplication(Base):
    __tablename__ = "user_application"
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("portfolio_company.id"))
    status = Column(String) # To Apply, Applied, Interviewing, Offer, Rejected
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    company = relationship("PortfolioCompany", back_populates="applications")
    email_threads = relationship("UserEmailThread", back_populates="application")

class UserEmailThread(Base):
    __tablename__ = "user_email_thread"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("user_application.id"))
    thread_id = Column(String) # Gmail Thread ID
    subject = Column(String)
    last_message_at = Column(DateTime(timezone=True))
    snippet = Column(String)

    application = relationship("UserApplication", back_populates="email_threads")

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
