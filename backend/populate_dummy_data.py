"""
Populate the database with dummy job applications for testing the dashboard.
"""
import sys
import os
import random
from datetime import datetime, timedelta

# Add parent directory to path to import backend modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from models import PortfolioCompany, CompanyApplication

def populate_dummy_data():
    db = SessionLocal()
    
    # Get all companies
    companies = db.query(PortfolioCompany).all()
    
    if not companies:
        print("No companies found! Run the scraper first.")
        return

    print(f"Found {len(companies)} companies. Generating dummy applications...")

    # Define dummy data scenarios
    scenarios = [
        {
            "status": "interested",
            "notes": "Looks like a great place to work. Strong engineering culture. Need to check if they have remote roles.",
            "email_draft": None,
            "sent": False
        },
        {
            "status": "reached_out",
            "notes": "Sent cold email to the CTO. Waiting for response.",
            "email_draft": "Hi [Name],\n\nI've been following [Company] for a while and love what you're doing with [Product].\n\nI'm a software engineer with 5 years of experience in...",
            "sent": True
        },
        {
            "status": "interviewing",
            "notes": "Recruiter screen went well. Technical interview scheduled for next Tuesday.",
            "email_draft": None,
            "sent": True
        },
        {
            "status": "applied",
            "notes": "Applied via their careers page. Referral from John Doe.",
            "email_draft": None,
            "sent": False
        },
        {
            "status": "rejected",
            "notes": "Not a good fit at this time. Revisit in 6 months.",
            "email_draft": None,
            "sent": True
        },
        {
            "status": "accepted",
            "notes": "Offer received! Negotiating salary.",
            "email_draft": None,
            "sent": True
        }
    ]

    # Randomly select 15-20 companies to add applications for
    # We'll skip companies that already have applications
    companies_to_process = [c for c in companies if not c.application]
    selected_companies = random.sample(companies_to_process, min(len(companies_to_process), 20))

    count = 0
    for company in selected_companies:
        scenario = random.choice(scenarios)
        
        # Create application
        app = CompanyApplication(
            company_id=company.id,
            status=scenario["status"],
            notes=scenario["notes"],
            founder_email_draft=scenario["email_draft"],
            founder_email_sent_at=datetime.now() - timedelta(days=random.randint(1, 30)) if scenario["sent"] else None,
            created_at=datetime.now() - timedelta(days=random.randint(1, 60))
        )
        
        db.add(app)
        count += 1
        print(f"Added application for {company.name}: {scenario['status']}")

    db.commit()
    db.close()
    print(f"\nSuccessfully added {count} dummy applications!")

if __name__ == "__main__":
    populate_dummy_data()
