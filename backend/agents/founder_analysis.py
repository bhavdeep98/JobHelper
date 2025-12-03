import asyncio
import os
import re
import json
from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from database import SessionLocal
from models import PortfolioCompany, FounderProfile
from openai import AsyncOpenAI

# Initialize OpenAI
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def get_founder_info(company_name, sequoia_url):
    """
    1. Scrape Sequoia page for founder names.
    2. Use LLM to generate profile.
    """
    founder_names = []
    
    # Scrape Sequoia Page
    if sequoia_url:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            try:
                print(f"Scraping {sequoia_url} for founders...")
                await page.goto(sequoia_url)
                # Try to find "Team" or "Founders" section
                # This is heuristic. Sequoia pages often list "Team" or "Founders"
                content = await page.content()
                
                # Simple heuristic: Look for "Founders" text and grab nearby names?
                # Or just dump the text and let LLM extract it.
                # Let's dump the text of the main content area.
                text_content = await page.inner_text("body")
                
                # Use LLM to extract names from the scraped text first
                extraction_prompt = f"""
                Extract the names of the founders of {company_name} from the following text.
                Return ONLY a JSON array of strings, e.g. ["Name 1", "Name 2"].
                If not found, return [].
                
                Text:
                {text_content[:4000]}
                """
                
                response = await client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": extraction_prompt}],
                    response_format={"type": "json_object"}
                )
                data = json.loads(response.choices[0].message.content)
                founder_names = data.get("founders", [])
                # Handle case where it returns just the list directly or wrapped
                if isinstance(data, list): founder_names = data
                
            except Exception as e:
                print(f"Error scraping {sequoia_url}: {e}")
            finally:
                await browser.close()

    if not founder_names:
        print(f"Could not find founders for {company_name} via scraping. Asking LLM directly...")
        # Fallback: Ask LLM directly (using its training data)
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": f"Who are the founders of the company '{company_name}'? Return a JSON object with a key 'founders' containing a list of names."}],
            response_format={"type": "json_object"}
        )
        data = json.loads(response.choices[0].message.content)
        founder_names = data.get("founders", [])

    if not founder_names:
        print(f"No founders found for {company_name}.")
        return None

    print(f"Found founders for {company_name}: {founder_names}")
    
    # Generate Profile for the primary founder (or combined)
    # For v1, we'll create one profile entry summarizing the "Founding Team"
    
    analysis_prompt = f"""
    Analyze the founders of {company_name}: {', '.join(founder_names)}.
    
    Generate a 'Founder Profile' JSON with the following fields:
    - founder_name: The name(s) of the key founder(s).
    - role: Their role (e.g. CEO, CTO).
    - background_summary: A brief summary of their background (education, previous companies).
    - thinking_patterns: A list of short strings describing their known mental models or business philosophy (e.g. "First Principles", "Blitzscaling").
    - social_links: A dictionary of guessed links (e.g. {{"linkedin": "..."}}).
    
    Use your internal knowledge to fill this in.
    """
    
    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": analysis_prompt}],
        response_format={"type": "json_object"}
    )
    
    return json.loads(response.choices[0].message.content)

def run_agent():
    db: Session = SessionLocal()
    companies = db.query(PortfolioCompany).filter(PortfolioCompany.founder_profile == None).all()
    
    print(f"Found {len(companies)} companies needing founder analysis.")
    
    for company in companies:
        # Extract URL from description if possible
        # Description format: "Portfolio company of Sequoia. Profile: https://..."
        match = re.search(r"Profile: (https?://[^\s]+)", company.description or "")
        sequoia_url = match.group(1) if match else None
        
        try:
            profile_data = asyncio.run(get_founder_info(company.name, sequoia_url))
            
            if profile_data:
                profile = FounderProfile(
                    company_id=company.id,
                    founder_name=profile_data.get("founder_name"),
                    role=profile_data.get("role"),
                    background_summary=profile_data.get("background_summary"),
                    thinking_patterns=profile_data.get("thinking_patterns"),
                    social_links=profile_data.get("social_links")
                )
                db.add(profile)
                db.commit()
                print(f"Saved profile for {company.name}")
            else:
                print(f"Skipping {company.name} (no info)")
                
        except Exception as e:
            print(f"Failed to process {company.name}: {e}")
            
    db.close()

if __name__ == "__main__":
    run_agent()
