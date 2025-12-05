import urllib.robotparser
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

def can_fetch(url, user_agent="JobHelperBot"):
    """Check robots.txt to see if we can fetch the url"""
    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    robots_url = f"{base_url}/robots.txt"
    
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
        return rp.can_fetch(user_agent, url)
    except:
        # If robots.txt doesn't exist or fails, usually implies allow, 
        # but we can be conservative or permissive. 
        # Standard practice: if no robots.txt, everything is allowed.
        return True

def scrape_portfolio(url):
    """Scrape the portfolio if allowed"""
    if not can_fetch(url):
        return {"error": "Scraping not allowed by robots.txt"}
    
    try:
        # Fake a browser UA just in case, but we identified as Bot in robots check
        headers = {"User-Agent": "JobHelperBot/1.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Extract text
        # Remove scripts and styles
        for script in soup(["script", "style"]):
            script.extract()
            
        text = soup.get_text()
        
        # Clean text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        return {"content": text[:5000]} # Limit to 5000 chars
    except Exception as e:
        return {"error": str(e)}
