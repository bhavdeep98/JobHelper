import asyncio
import os
import json
from sqlalchemy.orm import Session
from database import SessionLocal
from models import PortfolioCompany, ApprenticeshipScore
from openai import AsyncOpenAI

# Initialize OpenAI
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def calculate_apprenticeship_score(company):
    # Gather Context
    founder_info = "Unknown"
    if company.founder_profile:
        founder_info = f"{company.founder_profile.founder_name} ({company.founder_profile.role}). Background: {company.founder_profile.background_summary}"
    
    business_info = "Unknown"
    if company.company_insight:
        business_info = f"Model: {company.company_insight.business_model_analysis}. Strategy: {company.company_insight.strategy_summary}"
    
    hiring_info = "Unknown"
    if company.hiring_signals:
        signals = [f"- {s.signal_type}: {s.description}" for s in company.hiring_signals]
        hiring_info = "\n".join(signals)
        
    prompt = f"""
    Rate the "Apprenticeship Value" of working at '{company.name}' for an aspiring founder.
    
    Context:
    - Founders: {founder_info}
    - Business: {business_info}
    - Hiring Signals: {hiring_info}
    - Description: {company.description}
    
    Criteria for High Score (80-100):
    - High-growth phase (Series B/C or pre-IPO).
    - Exceptional founders (proven track record).
    - Strong "Mafia" potential (talent density).
    - Strategic clarity.
    
    Return a JSON object:
    {{
        "score": <float 0-100>,
        "reasoning": "Short explanation of why this is a good/bad place to learn."
    }}
    """
    
    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"[{company.name}] Error scoring: {e}")
        return None

def run_agent():
    db: Session = SessionLocal()
    companies = db.query(PortfolioCompany).all()
    
    print(f"Found {len(companies)} companies to score.")
    
    for company in companies:
        # Skip if already scored (optional)
        # if company.apprenticeship_score: continue
        
        try:
            result = asyncio.run(calculate_apprenticeship_score(company))
            
            if result:
                score = ApprenticeshipScore(
                    company_id=company.id,
                    score=result.get("score"),
                    reasoning=result.get("reasoning")
                )
                db.add(score)
                db.commit()
                print(f"[{company.name}] Scored: {result.get('score')}")
                
        except Exception as e:
            print(f"[{company.name}] Agent failed: {e}")
            
    db.close()

if __name__ == "__main__":
    run_agent()
