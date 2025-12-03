import asyncio
import os
import json
from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from database import SessionLocal
from models import PortfolioCompany, HiringSignal
from openai import AsyncOpenAI

# Initialize OpenAI
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def analyze_hiring_signals(company_name, careers_url):
    if not careers_url:
        return []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            print(f"[{company_name}] Scraping careers page: {careers_url}")
            await page.goto(careers_url, timeout=30000)
            
            # Dump text content
            text_content = await page.inner_text("body")
            
            # Truncate to avoid token limits (approx 10k chars)
            text_content = text_content[:10000]
            
            prompt = f"""
            Analyze the job listings/careers page text for '{company_name}'.
            
            Text:
            {text_content}
            
            Identify "Strategic Hiring Signals". Look for patterns in the open roles.
            Examples:
            - "Hiring many Sales roles" -> "GTM Expansion"
            - "Hiring Machine Learning Engineers" -> "AI Investment"
            - "Hiring in London/Berlin" -> "European Expansion"
            
            Return a JSON object with a key 'signals' containing a list of objects:
            {{
                "signal_type": "Short title (e.g. GTM Push)",
                "description": "Explanation of the signal based on roles found.",
                "confidence_score": 0.0 to 1.0
            }}
            """
            
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            data = json.loads(response.choices[0].message.content)
            return data.get("signals", [])
            
        except Exception as e:
            print(f"[{company_name}] Error analyzing hiring: {e}")
            return []
        finally:
            await browser.close()

def run_agent():
    db: Session = SessionLocal()
    companies = db.query(PortfolioCompany).all()
    
    print(f"Found {len(companies)} companies to analyze.")
    
    for company in companies:
        if not company.careers or company.careers.status != "ok":
            print(f"[{company.name}] Skipping (no careers page)")
            continue
            
        # Skip if already has signals (optional, for now we overwrite/append)
        # if company.hiring_signals: continue

        try:
            signals = asyncio.run(analyze_hiring_signals(company.name, company.careers.careers_url))
            
            for sig in signals:
                signal = HiringSignal(
                    company_id=company.id,
                    signal_type=sig.get("signal_type"),
                    description=sig.get("description"),
                    confidence_score=sig.get("confidence_score")
                )
                db.add(signal)
            
            db.commit()
            print(f"[{company.name}] Saved {len(signals)} hiring signals.")
                
        except Exception as e:
            print(f"[{company.name}] Agent failed: {e}")
            
    db.close()

if __name__ == "__main__":
    run_agent()
