"""
Run all data enrichment agents to populate company dossiers.
This will fill in:
- Founder profiles
- Company insights  
- Hiring signals
- Job postings
- Apprenticeship scores
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from models import PortfolioCompany
import importlib

def run_enrichment_for_companies(limit=None, min_year=None, max_year=None):
    """
    Run all enrichment agents for companies.
    
    Args:
        limit: Maximum number of companies to enrich (None = all)
        min_year: Minimum founded year filter
        max_year: Maximum founded year filter
    """
    db = SessionLocal()
    
    # Query companies
    query = db.query(PortfolioCompany)
    if min_year:
        query = query.filter(PortfolioCompany.founded_year >= min_year)
    if max_year:
        query = query.filter(PortfolioCompany.founded_year <= max_year)
    
    companies = query.limit(limit).all() if limit else query.all()
    
    print(f"\n{'='*60}")
    print(f"ENRICHMENT PLAN")
    print(f"{'='*60}")
    print(f"Total companies to enrich: {len(companies)}")
    if min_year or max_year:
        print(f"Year filter: {min_year or 'any'} - {max_year or 'any'}")
    print(f"\nAgents to run:")
    print(f"  1. careers_discovery.py - Find careers pages and jobs")
    print(f"  2. founder_analysis.py - Extract founder backgrounds")
    print(f"  3. hiring_analysis.py - Analyze hiring patterns")
    print(f"  4. business_model_agent.py - Analyze business model")
    print(f"  5. apprenticeship_scorer.py - Calculate scores")
    print(f"\n{'='*60}\n")
    
    # Ask for confirmation
    response = input("This will use OpenAI API credits. Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Cancelled.")
        db.close()
        return
    
    # Run each enrichment agent
    enrichment_agents = [
        ('careers_discovery', 'Careers Discovery'),
        ('founder_analysis', 'Founder Analysis'),
        ('hiring_analysis', 'Hiring Analysis'),
        ('business_model_agent', 'Business Model Analysis'),
        ('apprenticeship_scorer', 'Apprenticeship Scoring')
    ]
    
    for agent_module, agent_name in enrichment_agents:
        print(f"\n{'='*60}")
        print(f"Running: {agent_name}")
        print(f"{'='*60}\n")
        
        try:
            # Import and run the agent
            agent = importlib.import_module(f'agents.{agent_module}')
            
            # Most agents have a main function or process_companies function
            if hasattr(agent, 'process_companies'):
                agent.process_companies(companies)
            elif hasattr(agent, 'main'):
                agent.main()
            else:
                print(f"Warning: No entry point found for {agent_module}")
                
            print(f"\n✓ {agent_name} completed")
            
        except Exception as e:
            print(f"\n✗ {agent_name} failed: {str(e)}")
            continue
    
    print(f"\n{'='*60}")
    print(f"ENRICHMENT COMPLETE")
    print(f"{'='*60}\n")
    
    db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run data enrichment for companies')
    parser.add_argument('--limit', type=int, help='Max companies to process')
    parser.add_argument('--min-year', type=int, help='Minimum founded year')
    parser.add_argument('--max-year', type=int, help='Maximum founded year')
    
    args = parser.parse_args()
    
    run_enrichment_for_companies(
        limit=args.limit,
        min_year=args.min_year,
        max_year=args.max_year
    )
