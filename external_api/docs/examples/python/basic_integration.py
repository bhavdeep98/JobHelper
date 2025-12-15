#!/usr/bin/env python3
"""
JobHelper External API - Basic Python Integration Example

This example demonstrates the basic usage of the JobHelper External API
for resume matching and job search functionality.

Requirements:
    pip install requests

Usage:
    python basic_integration.py
"""

import requests
import json
import sys
from typing import Dict, List, Optional


class JobHelperClient:
    """Simple client for JobHelper External API."""
    
    def __init__(self, api_key: str, base_url: str = "https://api.jobhelper.com/v1"):
        """
        Initialize the JobHelper client.
        
        Args:
            api_key: Your API key for authentication
            base_url: Base URL for the API (default: production)
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "JobHelper-Python-Client/1.0"
        })
    
    def health_check(self) -> Dict:
        """Check API health and authentication."""
        try:
            response = self.session.get(f"{self.base_url}/health/auth")
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Health check failed: {e}")
            return {"error": str(e)}
    
    def match_resume(self, resume_data: Dict, options: Optional[Dict] = None) -> Dict:
        """
        Match a resume against available companies.
        
        Args:
            resume_data: Resume information dictionary
            options: Optional matching parameters
            
        Returns:
            Dictionary containing match results
        """
        payload = {"resume": resume_data}
        if options:
            payload["options"] = options
        
        try:
            response = self.session.post(
                f"{self.base_url}/match/resume",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 400:
                error_data = e.response.json()
                print(f"Validation Error: {error_data['error']['message']}")
                if 'field_errors' in error_data['error']['details']:
                    for field_error in error_data['error']['details']['field_errors']:
                        print(f"  - {field_error['field']}: {field_error['message']}")
            raise
    
    def search_jobs(self, requirements: Dict, options: Optional[Dict] = None) -> Dict:
        """
        Search for companies based on job requirements.
        
        Args:
            requirements: Job requirements dictionary
            options: Optional search parameters
            
        Returns:
            Dictionary containing search results
        """
        payload = {"requirements": requirements}
        if options:
            payload["options"] = options
        
        try:
            response = self.session.post(
                f"{self.base_url}/search/jobs",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Job search failed: {e}")
            raise
    
    def provide_feedback(self, recommendation_id: str, user_decision: str, 
                        additional_context: Optional[str] = None) -> Dict:
        """
        Provide feedback on a recommendation.
        
        Args:
            recommendation_id: ID from the match response
            user_decision: User's decision (accepted, rejected, applied, etc.)
            additional_context: Optional additional context
            
        Returns:
            Dictionary containing feedback response
        """
        payload = {
            "recommendation_id": recommendation_id,
            "user_decision": user_decision
        }
        if additional_context:
            payload["additional_context"] = additional_context
        
        try:
            response = self.session.post(
                f"{self.base_url}/feedback",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Feedback submission failed: {e}")
            raise


def create_sample_resume() -> Dict:
    """Create a sample resume for testing."""
    return {
        "name": "Sarah Chen",
        "email": "sarah.chen@email.com",
        "phone": "+1-555-123-4567",
        "location": "San Francisco, CA, USA",
        "skills": [
            {
                "name": "Python",
                "level": "advanced",
                "years_experience": 5
            },
            {
                "name": "React",
                "level": "advanced",
                "years_experience": 4
            },
            {
                "name": "Node.js",
                "level": "intermediate",
                "years_experience": 3
            },
            {
                "name": "TypeScript",
                "level": "advanced",
                "years_experience": 3
            },
            {
                "name": "PostgreSQL",
                "level": "intermediate",
                "years_experience": 4
            }
        ],
        "experience": [
            {
                "title": "Senior Full Stack Developer",
                "company": "TechStart Inc",
                "duration": "2 years",
                "description": "Led development of React-based SaaS platform with Node.js backend",
                "technologies": ["React", "Node.js", "TypeScript", "PostgreSQL", "AWS"],
                "achievements": [
                    "Increased application performance by 40%",
                    "Led team of 4 developers",
                    "Implemented CI/CD pipeline"
                ]
            },
            {
                "title": "Full Stack Developer",
                "company": "WebSolutions Corp",
                "duration": "3 years",
                "description": "Built web applications using Python and React",
                "technologies": ["Python", "Django", "React", "MySQL"],
                "achievements": [
                    "Delivered 12 client projects on time",
                    "Mentored 2 junior developers"
                ]
            }
        ],
        "education": [
            {
                "degree": "Bachelor of Science",
                "institution": "UC Berkeley",
                "year": 2018,
                "field": "Computer Science"
            }
        ],
        "preferences": {
            "remote_work": True,
            "company_stage": ["series-a", "series-b", "series-c"],
            "industry_preferences": ["fintech", "healthtech", "edtech"],
            "role_types": ["fullstack", "backend", "frontend"],
            "salary_range": {
                "min": 130000,
                "max": 180000,
                "currency": "USD"
            }
        }
    }


def create_sample_job_requirements() -> Dict:
    """Create sample job requirements for testing."""
    return {
        "skills": [
            {"name": "React", "importance": "required"},
            {"name": "TypeScript", "importance": "required"},
            {"name": "Node.js", "importance": "preferred"},
            {"name": "GraphQL", "importance": "nice-to-have"}
        ],
        "experience_level": "senior",
        "company_preferences": {
            "stages": ["series-a", "series-b"],
            "industries": ["fintech", "edtech"],
            "locations": ["san-francisco", "new-york", "remote"],
            "company_size": ["51-200", "201-500"],
            "remote_friendly": True
        },
        "role_type": "senior-fullstack-engineer",
        "salary_range": {
            "min": 140000,
            "max": 200000,
            "currency": "USD"
        }
    }


def print_match_results(matches: Dict):
    """Pretty print match results."""
    print(f"\n🎯 Found {matches['total_matches']} company matches:")
    print(f"⏱️  Processing time: {matches['processing_time_ms']}ms")
    print("=" * 80)
    
    for i, match in enumerate(matches['matches'], 1):
        company = match['company']
        explanation = match['explanation']
        
        print(f"\n{i}. {company['name']} (Score: {match['match_score']}/100)")
        print(f"   📍 {company['hq_city']}, {company['hq_country']}")
        print(f"   🏢 {company['sector_primary']} • {company['funding_stage'].title()}")
        print(f"   👥 {company['company_size']} employees")
        print(f"   🌐 Remote: {'Yes' if company['remote_friendly'] else 'No'}")
        
        print(f"\n   💡 {explanation['summary']}")
        
        if explanation['skill_alignment']:
            print("   🎯 Skill Matches:")
            for skill in explanation['skill_alignment'][:3]:  # Show top 3
                print(f"      • {skill}")
        
        if explanation['hiring_signals']:
            print("   📈 Hiring Signals:")
            for signal in explanation['hiring_signals'][:2]:  # Show top 2
                print(f"      • {signal}")
        
        print(f"   🔗 Recommendation ID: {match['recommendation_id']}")


def print_job_search_results(results: Dict):
    """Pretty print job search results."""
    print(f"\n🔍 Found {results['total_results']} companies hiring:")
    print(f"⏱️  Processing time: {results['processing_time_ms']}ms")
    print("=" * 80)
    
    for i, result in enumerate(results['companies'], 1):
        company = result['company']
        criteria = result['matching_criteria']
        
        print(f"\n{i}. {company['name']} (Relevance: {result['relevance_score']}/100)")
        print(f"   📍 {company['hq_city']}, {company['hq_country']}")
        print(f"   🏢 {company['sector_primary']} • {company['funding_stage'].title()}")
        
        if criteria['skill_matches']:
            print("   ✅ Matching Skills:")
            for skill in criteria['skill_matches'][:3]:
                print(f"      • {skill}")
        
        if 'job_postings' in result and result['job_postings']:
            print("   💼 Open Positions:")
            for job in result['job_postings'][:2]:
                print(f"      • {job['title']} ({job['department']})")


def main():
    """Main example function."""
    # Replace with your actual API key
    API_KEY = "your-api-key-here"
    
    if API_KEY == "your-api-key-here":
        print("❌ Please set your API key in the script before running!")
        print("   Contact api-access@jobhelper.com to get your API key.")
        sys.exit(1)
    
    # Initialize client
    client = JobHelperClient(API_KEY)
    
    print("🚀 JobHelper External API - Basic Integration Example")
    print("=" * 60)
    
    # 1. Health Check
    print("\n1️⃣  Checking API health and authentication...")
    health = client.health_check()
    if 'error' in health:
        print(f"❌ Health check failed: {health['error']}")
        sys.exit(1)
    
    print(f"✅ Connected successfully!")
    print(f"   Client: {health['client_name']}")
    print(f"   Rate Limit: {health['rate_limit']['requests_per_minute']}/min")
    
    # 2. Resume Matching
    print("\n2️⃣  Testing resume matching...")
    sample_resume = create_sample_resume()
    
    try:
        matches = client.match_resume(
            sample_resume,
            options={
                "max_results": 5,
                "min_score": 70,
                "include_explanations": True
            }
        )
        print_match_results(matches)
        
        # Store first recommendation ID for feedback example
        first_recommendation_id = None
        if matches['matches']:
            first_recommendation_id = matches['matches'][0]['recommendation_id']
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Resume matching failed: {e}")
        return
    
    # 3. Job Requirements Search
    print("\n\n3️⃣  Testing job requirements search...")
    sample_requirements = create_sample_job_requirements()
    
    try:
        job_results = client.search_jobs(
            sample_requirements,
            options={
                "max_results": 3,
                "include_job_postings": True
            }
        )
        print_job_search_results(job_results)
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Job search failed: {e}")
    
    # 4. Feedback Example (if we have a recommendation ID)
    if first_recommendation_id:
        print(f"\n4️⃣  Testing feedback submission...")
        try:
            feedback_response = client.provide_feedback(
                recommendation_id=first_recommendation_id,
                user_decision="interested",
                additional_context="Company looks promising, will research more"
            )
            print(f"✅ Feedback submitted successfully!")
            print(f"   Impact: {feedback_response['learning_impact']}")
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Feedback submission failed: {e}")
    
    print("\n🎉 Basic integration example completed successfully!")
    print("\nNext steps:")
    print("• Review the API Reference for more advanced features")
    print("• Implement error handling and rate limiting for production")
    print("• Explore async processing for large datasets")
    print("• Set up monitoring and logging")


if __name__ == "__main__":
    main()