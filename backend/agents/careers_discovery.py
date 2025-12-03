import asyncio
import re
from datetime import datetime
from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from database import SessionLocal
from models import PortfolioCompany, CompanyCareers

async def find_careers_page(company_name, sequoia_url, current_website_url=None):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        page = await context.new_page()
        
        real_website_url = current_website_url

        # Step 1: Get Real Website URL from Sequoia Profile if we don't have it
        if not real_website_url and sequoia_url:
            try:
                print(f"[{company_name}] Visiting Sequoia profile: {sequoia_url}")
                await page.goto(sequoia_url, timeout=30000)
                
                # Heuristic: Sequoia usually has a "Website" link or an icon
                # Let's look for an anchor that looks like an external site
                # Often it's in a sidebar or header.
                # We'll look for any link that is NOT sequoia and matches the company name loosely
                
                # Better approach: Extract all links and find the one that looks most like the company
                links = await page.evaluate("""() => {
                    return Array.from(document.querySelectorAll('a')).map(a => a.href)
                }""")
                
                # Filter for likely candidates
                candidates = [l for l in links if "sequoia" not in l and "twitter" not in l and "linkedin" not in l and "facebook" not in l]
                # Simple heuristic: shortest URL that is not empty? 
                # Or look for specific class?
                
                # Let's try to find a specific "social-link" or "company-link" class if it exists
                # Or just take the first candidate that isn't javascript: or mailto:
                for cand in candidates:
                    if cand.startswith("http"):
                        real_website_url = cand
                        break
                
                print(f"[{company_name}] Found website URL: {real_website_url}")

            except Exception as e:
                print(f"[{company_name}] Error fetching Sequoia profile: {e}")

        if not real_website_url:
            print(f"[{company_name}] Could not determine website URL.")
            await browser.close()
            return None, None

        # Step 2: Find Careers Page
        careers_url = None
        try:
            print(f"[{company_name}] Visiting website: {real_website_url}")
            await page.goto(real_website_url, timeout=30000)
            
            # 1. Check for "Careers", "Jobs", "Join Us" links
            # We use a case-insensitive regex for the text content
            element = page.get_by_text(re.compile(r"careers|jobs|join us|we're hiring|work with us", re.IGNORECASE)).first
            
            if await element.count() > 0:
                # Get the parent 'a' tag if the text is inside a span/div inside an a
                # Playwright's get_by_text might return the text node. 
                # Let's try to click it? No, we want the URL.
                
                # Let's use query selector with xpath for robustness
                # //a[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'careers')]
                
                href = await page.evaluate("""() => {
                    const keywords = ['careers', 'jobs', 'join us', 'work with us'];
                    const anchors = Array.from(document.querySelectorAll('a'));
                    for (const a of anchors) {
                        const text = a.innerText.toLowerCase();
                        if (keywords.some(k => text.includes(k))) {
                            return a.href;
                        }
                    }
                    return null;
                }""")
                
                if href:
                    careers_url = href
                    print(f"[{company_name}] Found careers link: {careers_url}")
            
            # 2. Fallback: Try /careers or /jobs
            if not careers_url:
                candidates = [f"{real_website_url.rstrip('/')}/careers", f"{real_website_url.rstrip('/')}/jobs"]
                for cand in candidates:
                    try:
                        response = await page.goto(cand, timeout=10000)
                        if response.status < 400:
                            careers_url = cand
                            print(f"[{company_name}] Guess worked: {careers_url}")
                            break
                    except:
                        continue

        except Exception as e:
            print(f"[{company_name}] Error finding careers page: {e}")

        await browser.close()
        return real_website_url, careers_url

def run_agent():
    db: Session = SessionLocal()
    companies = db.query(PortfolioCompany).all()
    
    print(f"Found {len(companies)} companies to scan.")
    
    for company in companies:
        # Extract Sequoia URL if we don't have website_url
        sequoia_url = None
        if company.description:
            match = re.search(r"Profile: (https?://[^\s]+)", company.description)
            if match:
                sequoia_url = match.group(1)
        
        # Skip if we already have a careers URL (unless we want to refresh)
        if company.careers and company.careers.status == "ok":
            continue

        try:
            website_url, careers_url = asyncio.run(find_careers_page(company.name, sequoia_url, company.website_url))
            
            # Update Website URL
            if website_url and website_url != company.website_url:
                company.website_url = website_url
                db.commit()
            
            # Update Careers URL
            if careers_url:
                if not company.careers:
                    company.careers = CompanyCareers(company_id=company.id)
                
                company.careers.careers_url = careers_url
                company.careers.status = "ok"
                company.careers.last_checked_at = datetime.now()
                db.add(company.careers)
                db.commit()
                print(f"[{company.name}] Saved careers URL.")
            else:
                print(f"[{company.name}] No careers page found.")
                
        except Exception as e:
            print(f"[{company.name}] Agent failed: {e}")
            
    db.close()

if __name__ == "__main__":
    run_agent()
