from database import SessionLocal
from models import User
import json

def populate_demo_profiles():
    db = SessionLocal()
    
    demos = [
        {
            "email": "swaroop@example.com",
            "name": "Swaroop C H",
            "bio": "Author of A Byte of Python. Engineering Leader.",
            "portfolio_url": "https://swarooprm.github.io/",
            "theme": "minimalist",
            "skills": ["Python", "Leadership", "Writing"],
            "custom_content": """# Swaroop C H

I am an engineering leader and author. I wrote [A Byte of Python](https://python.swaroopch.com).

## Work
- **Head of Engineering** at Frappe
- **Author** of A Byte of Python (read by millions)

## Philosophy
> "Simplicity is the ultimate sophistication."

I believe in building simple, robust systems that empower users.
"""
        },
        {
            "email": "sara@example.com",
            "name": "Sara Hooker",
            "bio": "VP of Research at Cohere. formerly Google Brain.",
            "portfolio_url": "https://www.sarahooker.me/",
            "theme": "modern",
            "skills": ["AI Research", "Deep Learning", "Efficiency"],
            "custom_content": """# Sara Hooker

VP of Research at [Cohere](https://cohere.ai). My work focuses on training efficiency and interpretability in deep learning.

## Research Highlights
- **The Hardware Lottery**: How hardware determines research success.
- **Characterizing Prediction Privacy**: Understanding data leakage.

## Speaking
I frequently speak at NeurIPS, ICML, and other top AI conferences about the future of efficient AI.
"""
        },
        {
            "email": "sam@example.com",
            "name": "Sam Rawal",
            "bio": "Hacker. Builder. Explorer.",
            "portfolio_url": "https://samrawal.com/",
            "theme": "cyberpunk",
            "skills": ["Security", "Blockchain", "Rust"],
            "custom_content": """# Sam Rawal / root

$ whoami
> Security Researcher & Engineer

$ cat interests.txt
> - Cryptography
> - Distributed Systems
> - Rust

## Projects
1. **Zero Knowledge Proofs**: Implementing ZK-SNARKs in Rust.
2. **Eth Security**: Auditing smart contracts for major protocols.

_Ready to build the future._
"""
        }
    ]

    for demo in demos:
        user = db.query(User).filter(User.email == demo["email"]).first()
        if not user:
            user = User(email=demo["email"])
            db.add(user)
        
        user.name = demo["name"]
        user.bio = demo["bio"]
        user.portfolio_url = demo["portfolio_url"]
        user.theme = demo["theme"]
        user.skills = demo["skills"]
        user.custom_content = demo["custom_content"]
        
        print(f"Updated profile for {demo['name']}")

    db.commit()
    db.close()
    print("Demo profiles populated successfully!")

if __name__ == "__main__":
    populate_demo_profiles()
