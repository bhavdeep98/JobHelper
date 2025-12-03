"""
RAG Chat Agent for answering questions about companies.
Uses SQL queries + OpenAI GPT to provide intelligent responses.
"""
import os
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from models import PortfolioCompany, FounderProfile, CompanyInsight, HiringSignal, CompanyJobPosting, ApprenticeshipScore, VCInvestment, VCFirm
import openai

# Initialize OpenAI
openai.api_key = os.getenv("OPENAI_API_KEY")

def build_company_context(companies: List[PortfolioCompany], limit: int = 10) -> str:
    """Build context string from company data for GPT"""
    context_parts = []
    
    for i, company in enumerate(companies[:limit], 1):
        company_info = [
            f"{i}. **{company.name}**",
            f"   - Description: {company.description or 'N/A'}",
            f"   - Founded: {company.founded_year or 'Unknown'}",
            f"   - Location: {company.hq_city}, {company.hq_country}" if company.hq_city else "",
            f"   - Sector: {company.sector_primary or 'N/A'}",
        ]
        
        # Add VC info if available
        if company.investments:
            vc_names = [inv.vc_firm.name for inv in company.investments if inv.vc_firm]
            if vc_names:
                company_info.append(f"   - Investors: {', '.join(vc_names)}")
        
        # Add apprenticeship score if available
        if company.apprenticeship_score and hasattr(company.apprenticeship_score, 'total_score'):
            company_info.append(f"   - Apprenticeship Score: {company.apprenticeship_score.total_score}/100")
        
        # Add founder info if available
        if company.founder_profile:
            company_info.append(f"   - Founders: {company.founder_profile.founder_names or 'N/A'}")
        
        # Add job postings count if available
        if company.job_postings:
            company_info.append(f"   - Active Jobs: {len(company.job_postings)}")
        
        context_parts.append("\n".join([line for line in company_info if line]))
    
    return "\n\n".join(context_parts)

def query_companies(
    db: Session,
    filters: Optional[Dict[str, Any]] = None
) -> List[PortfolioCompany]:
    """Query companies based on filters"""
    query = db.query(PortfolioCompany)
    
    if not filters:
        return query.limit(20).all()
    
    # Apply VC firm filter
    if filters.get("vcFirm"):
        query = query.join(VCInvestment).join(VCFirm).filter(VCFirm.slug == filters["vcFirm"])
    
    # Apply founded year filters
    if filters.get("minFoundedYear"):
        query = query.filter(PortfolioCompany.founded_year >= filters["minFoundedYear"])
    if filters.get("maxFoundedYear"):
        query = query.filter(PortfolioCompany.founded_year <= filters["maxFoundedYear"])
    
    # Apply stage filter (if we have funding data)
    if filters.get("stage"):
        # This would need CompanyFundingSnapshot relationship
        pass
    
    # Limit results to avoid overwhelming context
    return query.limit(50).all()

def answer_question(
    question: str,
    db: Session,
    filters: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Answer a question using RAG approach:
    1. Query relevant companies from database
    2. Build context from company data
    3. Send to OpenAI with context
    4. Return structured answer
    """
    
    # Query companies based on filters
    companies = query_companies(db, filters)
    
    if not companies:
        return {
            "answer": "I don't have any companies matching your current filters. Try adjusting your search criteria.",
            "sources": [],
            "company_count": 0
        }
    
    # Build context for GPT
    context = build_company_context(companies)
    
    # Create system prompt
    system_prompt = """You are a helpful assistant for a founder development platform. 
Your role is to help users discover startup opportunities and learn about companies.

You have access to information about portfolio companies including:
- Company descriptions and sectors
- Founding year and location
- Investors (VC firms)
- Apprenticeship scores (how good they are for learning)
- Founder information
- Job postings

Answer questions naturally and helpfully. If you're not sure, say so. 
Always cite specific companies when making claims.
Keep responses concise but informative."""

    # Create user prompt with context
    user_prompt = f"""Based on the following companies in our database:

{context}

Question: {question}

Please provide a helpful answer based on the available data."""

    try:
        # Call OpenAI
        response = openai.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        answer = response.choices[0].message.content
        
        # Extract company IDs for source attribution
        company_ids = [c.id for c in companies[:10]]
        
        return {
            "answer": answer,
            "sources": company_ids,
            "company_count": len(companies)
        }
        
    except Exception as e:
        return {
            "answer": f"I encountered an error processing your question: {str(e)}",
            "sources": [],
            "company_count": len(companies)
        }

if __name__ == "__main__":
    # Test the chat agent
    from database import SessionLocal
    
    db = SessionLocal()
    
    # Test question
    result = answer_question(
        "Which Y Combinator companies are in the database?",
        db,
        filters={"vcFirm": "yc"}
    )
    
    print(f"Answer: {result['answer']}")
    print(f"Sources: {result['sources']}")
    print(f"Company count: {result['company_count']}")
    
    db.close()
