import asyncio
import re
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import VCFirm, PortfolioCompany, VCInvestment, Base

# Ensure tables exist
Base.metadata.create_all(bind=engine)

YC_COMPANIES_URL = "https://www.ycombinator.com/companies"

def parse_batch_to_year(batch: str) -> int:
    """
    Parse YC batch format to get founded year.
    Examples: W24 -> 2024, S23 -> 2023, W23 -> 2023
    """
    match = re.search(r'[WS](\d{2})', batch)
    if match:
        year_suffix = int(match.group(1))
        # Convert 2-digit year to 4-digit (23 -> 2023, 24 -> 2024)
        if year_suffix >= 0 and year_suffix <= 30:  # 2000-2030
            return 2000 + year_suffix
        else:
            return 1900 + year_suffix
    return None

async def scrape_yc():
    """Scrape Y Combinator companies directory"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print(f"Navigating to {YC_COMPANIES_URL}...")
        await page.goto(YC_COMPANIES_URL, timeout=60000)
        
        # Wait for content to load - YC uses dynamic loading
        await page.wait_for_timeout(3000)
        
        # Try to load more companies by scrolling
        print("Scrolling to load more companies...")
        for i in range(10):  # Increased scrolls to get more companies
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(2000)
            print(f"  Scroll {i+1}/10")
        
        companies = []
        
        # YC directory structure: Each company is in an <a class="_company_i9oky_355">
        # Batch info is in nested <a class="_tagLink_i9oky_1040">
        company_elements = await page.query_selector_all("a._company_i9oky_355")
        
        print(f"Found {len(company_elements)} company cards.")
        
        for el in company_elements:
            try:
                # Get company URL
                url = await el.get_attribute("href")
                if not url:
                    continue
                
                # Extract company info from the card
                # Company name is in a div/span within the card
                name_element = await el.query_selector("div, span")
                company_name = await name_element.inner_text() if name_element else ""
                company_name = company_name.strip().split('\n')[0]  # First line is usually the name
                
                # Extract batch from tagLink element within this card
                batch_element = await el.query_selector("a._tagLink_i9oky_1040")
                batch_text = None
                founded_year = None
                
                if batch_element:
                    batch_text = await batch_element.inner_text()
                    batch_text = batch_text.strip()
                    
                    # Parse batch like "Winter 2024" -> W24
                    season_match = re.search(r'(Winter|Summer)\s+(\d{4})', batch_text, re.IGNORECASE)
                    if season_match:
                        season = season_match.group(1).lower()
                        year = int(season_match.group(2))
                        
                        # Create short batch format
                        season_code = 'W' if season == 'winter' else 'S'
                        batch = f"{season_code}{str(year)[-2:]}"  # "2024" -> "24"
                        founded_year = year
                    else:
                        batch = batch_text
                
                # Make full URL
                full_url = f"https://www.ycombinator.com{url}" if url.startswith('/') else url
                
                if company_name and len(company_name) > 1:
                    companies.append({
                        "name": company_name,
                        "batch": batch if batch_element else None,
                        "batch_text": batch_text,
                        "founded_year": founded_year,
                        "yc_url": full_url
                    })
                    
            except Exception as e:
                print(f"Error processing element: {e}")
                continue
        
        await browser.close()
        return companies

def save_yc_companies(companies):
    """Save YC companies to database"""
    db: Session = SessionLocal()
    
    # Ensure Y Combinator exists as a VC Firm
    yc = db.query(VCFirm).filter(VCFirm.slug == "yc").first()
    if not yc:
        yc = VCFirm(
            name="Y Combinator",
            slug="yc",
            website="https://www.ycombinator.com",
            hq_country="USA",
            hq_city="Mountain View"
        )
        db.add(yc)
        db.commit()
        db.refresh(yc)
        print("Created VC Firm: Y Combinator")
    
    count = 0
    updated = 0
    
    for company_data in companies:
        # Check if company exists
        company = db.query(PortfolioCompany).filter(
            PortfolioCompany.name == company_data["name"]
        ).first()
        
        if not company:
            # Create new company
            company = PortfolioCompany(
                name=company_data["name"],
                description=f"Y Combinator {company_data.get('batch', '')} company. Profile: {company_data['yc_url']}",
                founded_year=company_data.get("founded_year"),
                is_us_company=True  # Most YC companies are US-based
            )
            db.add(company)
            db.flush()
            
            # Create investment record
            investment = VCInvestment(
                vc_firm_id=yc.id,
                company_id=company.id,
                first_invested_stage=company_data.get("batch", "Unknown")
            )
            db.add(investment)
            count += 1
        else:
            # Update founded_year if we have it and it's not set
            if company_data.get("founded_year") and not company.founded_year:
                company.founded_year = company_data["founded_year"]
                updated += 1
    
    db.commit()
    print(f"Imported {count} new YC companies, updated {updated} companies with founded_year.")
    db.close()

if __name__ == "__main__":
    print("Starting Y Combinator scraper...")
    companies = asyncio.run(scrape_yc())
    print(f"Scraped {len(companies)} companies from YC directory.")
    
    # Show a few examples
    print("\nSample companies:")
    for company in companies[:5]:
        print(f"  - {company['name']} ({company.get('batch', 'N/A')}) - Founded: {company.get('founded_year', 'N/A')}")
    
    save_yc_companies(companies)
    print("Done!")
