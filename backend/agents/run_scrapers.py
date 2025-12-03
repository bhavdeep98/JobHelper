"""
Utility script to run all portfolio company scrapers.
Executes Sequoia and Y Combinator scrapers sequentially.
"""
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

def run_all_scrapers():
    print("=" * 60)
    print("Starting Portfolio Company Data Collection")
    print("=" * 60)
    
    # Run Sequoia scraper
    print("\n[1/2] Running Sequoia Capital scraper...")
    print("-" * 60)
    try:
        from agents import sequoia_scraper
        companies = sequoia_scraper.asyncio.run(sequoia_scraper.scrape_sequoia())
        print(f"✓ Scraped {len(companies)} companies from Sequoia")
        sequoia_scraper.save_companies(companies)
    except Exception as e:
        print(f"✗ Error running Sequoia scraper: {e}")
    
    # Run YC scraper
    print("\n[2/2] Running Y Combinator scraper...")
    print("-" * 60)
    try:
        from agents import yc_scraper
        companies = yc_scraper.asyncio.run(yc_scraper.scrape_yc())
        print(f"✓ Scraped {len(companies)} companies from YC")
        yc_scraper.save_yc_companies(companies)
    except Exception as e:
        print(f"✗ Error running YC scraper: {e}")
    
    print("\n" + "=" * 60)
    print("Data collection complete!")
    print("=" * 60)
    
    # Show summary
    from database import SessionLocal
    from models import PortfolioCompany
    
    db = SessionLocal()
    total_companies = db.query(PortfolioCompany).count()
    companies_with_year = db.query(PortfolioCompany).filter(
        PortfolioCompany.founded_year.isnot(None)
    ).count()
    db.close()
    
    print(f"\nDatabase Summary:")
    print(f"  Total companies: {total_companies}")
    print(f"  With founded_year: {companies_with_year}")
    print(f"  Missing founded_year: {total_companies - companies_with_year}")

if __name__ == "__main__":
    run_all_scrapers()
