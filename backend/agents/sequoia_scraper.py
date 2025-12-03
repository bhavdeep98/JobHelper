import asyncio
from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import VCFirm, PortfolioCompany, VCInvestment, Base

# Ensure tables exist
Base.metadata.create_all(bind=engine)

SEQUOIA_URL = "https://www.sequoiacap.com/our-companies/"

async def scrape_sequoia():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print(f"Navigating to {SEQUOIA_URL}...")
        await page.goto(SEQUOIA_URL)
        
        # Wait for the company grid to load
        # Note: Selectors might need adjustment based on actual site structure
        # This is a best-guess based on typical structures, we might need to debug
        try:
            await page.wait_for_selector(".company-listing", timeout=10000)
        except:
            print("Could not find .company-listing, dumping page content for debugging...")
            # In a real scenario, we'd inspect the page. For now, let's assume a generic structure or try to find links.
            pass

        # Extract company elements
        # This part is highly dependent on the actual DOM. 
        # I will write a generic extractor that looks for common patterns if specific classes fail.
        
        companies = []
        
        # Hypothetical selector - we will likely need to refine this after the first run
        # Let's try to find all links that look like company cards
        company_elements = await page.query_selector_all("a[href*='/companies/']")
        
        if not company_elements:
             # Fallback: Try to find any list items in a grid
             company_elements = await page.query_selector_all(".companies-list-item")

        print(f"Found {len(company_elements)} potential company elements.")

        for el in company_elements:
            name = await el.inner_text()
            url = await el.get_attribute("href")
            
            # Clean up
            name = name.strip().split('\n')[0]
            
            if name and url:
                companies.append({
                    "name": name,
                    "sequoia_url": url
                })

        await browser.close()
        return companies

def save_companies(companies):
    db: Session = SessionLocal()
    
    # Ensure Sequoia exists as a VC Firm
    sequoia = db.query(VCFirm).filter(VCFirm.slug == "sequoia").first()
    if not sequoia:
        sequoia = VCFirm(
            name="Sequoia Capital",
            slug="sequoia",
            website="https://www.sequoiacap.com",
            hq_country="USA",
            hq_city="Menlo Park"
        )
        db.add(sequoia)
        db.commit()
        db.refresh(sequoia)
        print("Created VC Firm: Sequoia Capital")

    count = 0
    for company_data in companies:
        # Check if exists
        company = db.query(PortfolioCompany).filter(PortfolioCompany.name == company_data["name"]).first()
        
        if not company:
            company = PortfolioCompany(
                name=company_data["name"],
                # We don't have the real website URL yet, just the Sequoia profile URL
                # We'll need a separate step to visit the profile and get the real URL
                description=f"Portfolio company of Sequoia. Profile: {company_data['sequoia_url']}",
                is_us_company=False # Default
            )
            db.add(company)
            db.flush() # Get ID
            
            # Create investment record
            investment = VCInvestment(
                vc_firm_id=sequoia.id,
                company_id=company.id,
                first_invested_stage="Unknown" # To be enriched
            )
            db.add(investment)
            count += 1
    
    db.commit()
    print(f"Imported {count} new companies.")
    db.close()

if __name__ == "__main__":
    companies = asyncio.run(scrape_sequoia())
    print(f"Scraped {len(companies)} companies.")
    save_companies(companies)
