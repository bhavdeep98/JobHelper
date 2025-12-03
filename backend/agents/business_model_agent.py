import asyncio
import os
import json
from sqlalchemy.orm import Session
from database import SessionLocal
from models import PortfolioCompany, CompanyInsight
from openai import AsyncOpenAI

# Initialize OpenAI
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def analyze_business_model(company_name, description):
    prompt = f"""
    Analyze the business model of '{company_name}'.
    Context: {description}
    
    Generate a JSON object with the following fields:
    - business_model_analysis: How they make money (e.g. "B2B SaaS charging per seat").
    - strategy_summary: What is their core strategy to win? (e.g. "Bottom-up adoption").
    - key_risks: Top 1-2 existential risks.
    - moats: What is their competitive advantage? (e.g. "Network Effects", "Data").
    
    Use your internal knowledge if the description is sparse.
    """
    
    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"Error analyzing {company_name}: {e}")
        return None

def run_agent():
    db: Session = SessionLocal()
    # Find companies without insights
    companies = db.query(PortfolioCompany).filter(PortfolioCompany.company_insight == None).all()
    
    print(f"Found {len(companies)} companies needing business model analysis.")
    
    for company in companies:
        try:
            print(f"Analyzing {company.name}...")
            insight_data = asyncio.run(analyze_business_model(company.name, company.description))
            
            if insight_data:
                insight = CompanyInsight(
                    company_id=company.id,
                    business_model_analysis=insight_data.get("business_model_analysis"),
                    strategy_summary=insight_data.get("strategy_summary"),
                    key_risks=insight_data.get("key_risks"),
                    moats=insight_data.get("moats")
                )
                db.add(insight)
                db.commit()
                print(f"Saved insights for {company.name}")
            else:
                print(f"Skipping {company.name} (failed)")
                
        except Exception as e:
            print(f"Failed to process {company.name}: {e}")
            
    db.close()

if __name__ == "__main__":
    run_agent()
