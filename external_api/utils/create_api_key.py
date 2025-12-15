#!/usr/bin/env python3
"""
Utility script to create API keys for testing and client onboarding.
"""
import sys
import os
import secrets
import hashlib
from datetime import datetime

# Add parent directory to path to import models
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from database import get_db, engine
from models import APIKey, Base

def generate_api_key() -> str:
    """Generate a secure random API key"""
    return f"jh_{secrets.token_urlsafe(32)}"

def hash_api_key(api_key: str) -> str:
    """Hash API key for secure storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()

def create_api_key(
    client_name: str,
    tier: str = "standard",
    rate_limit_per_minute: int = None,
    rate_limit_per_hour: int = None
) -> tuple[str, APIKey]:
    """
    Create a new API key for a client
    
    Args:
        client_name: Name of the client organization
        tier: Client tier (standard, premium, enterprise)
        rate_limit_per_minute: Custom minute rate limit (optional)
        rate_limit_per_hour: Custom hour rate limit (optional)
        
    Returns:
        Tuple of (api_key, api_key_record)
    """
    # Generate API key
    api_key = generate_api_key()
    key_hash = hash_api_key(api_key)
    
    # Set default rate limits based on tier
    tier_limits = {
        "standard": {"minute": 100, "hour": 1000},
        "premium": {"minute": 500, "hour": 10000},
        "enterprise": {"minute": 2000, "hour": 50000}
    }
    
    if tier not in tier_limits:
        raise ValueError(f"Invalid tier: {tier}. Must be one of: {list(tier_limits.keys())}")
    
    minute_limit = rate_limit_per_minute or tier_limits[tier]["minute"]
    hour_limit = rate_limit_per_hour or tier_limits[tier]["hour"]
    
    # Create database record
    db: Session = next(get_db())
    try:
        api_key_record = APIKey(
            key_hash=key_hash,
            client_name=client_name,
            tier=tier,
            rate_limit_per_minute=minute_limit,
            rate_limit_per_hour=hour_limit,
            is_active=True
        )
        
        db.add(api_key_record)
        db.commit()
        db.refresh(api_key_record)
        
        print(f"✅ API Key created successfully!")
        print(f"Client: {client_name}")
        print(f"Tier: {tier}")
        print(f"Rate Limits: {minute_limit}/minute, {hour_limit}/hour")
        print(f"API Key: {api_key}")
        print(f"⚠️  Store this key securely - it cannot be retrieved again!")
        
        return api_key, api_key_record
        
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

def list_api_keys():
    """List all existing API keys (without showing the actual keys)"""
    db: Session = next(get_db())
    try:
        api_keys = db.query(APIKey).all()
        
        if not api_keys:
            print("No API keys found.")
            return
        
        print("\n📋 Existing API Keys:")
        print("-" * 80)
        print(f"{'ID':<4} {'Client Name':<20} {'Tier':<12} {'Rate Limits':<20} {'Active':<8} {'Created':<20}")
        print("-" * 80)
        
        for key in api_keys:
            rate_limits = f"{key.rate_limit_per_minute}/min, {key.rate_limit_per_hour}/hr"
            created = key.created_at.strftime("%Y-%m-%d %H:%M") if key.created_at else "Unknown"
            active = "✅ Yes" if key.is_active else "❌ No"
            
            print(f"{key.id:<4} {key.client_name:<20} {key.tier:<12} {rate_limits:<20} {active:<8} {created:<20}")
        
    finally:
        db.close()

def deactivate_api_key(client_name: str):
    """Deactivate an API key by client name"""
    db: Session = next(get_db())
    try:
        api_key = db.query(APIKey).filter(APIKey.client_name == client_name).first()
        
        if not api_key:
            print(f"❌ No API key found for client: {client_name}")
            return
        
        api_key.is_active = False
        db.commit()
        
        print(f"✅ API key for {client_name} has been deactivated.")
        
    finally:
        db.close()

if __name__ == "__main__":
    # Ensure database tables exist
    Base.metadata.create_all(bind=engine)
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python create_api_key.py create <client_name> [tier] [minute_limit] [hour_limit]")
        print("  python create_api_key.py list")
        print("  python create_api_key.py deactivate <client_name>")
        print("\nTiers: standard (100/min, 1000/hr), premium (500/min, 10000/hr), enterprise (2000/min, 50000/hr)")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "create":
        if len(sys.argv) < 3:
            print("❌ Client name is required")
            sys.exit(1)
        
        client_name = sys.argv[2]
        tier = sys.argv[3] if len(sys.argv) > 3 else "standard"
        minute_limit = int(sys.argv[4]) if len(sys.argv) > 4 else None
        hour_limit = int(sys.argv[5]) if len(sys.argv) > 5 else None
        
        try:
            create_api_key(client_name, tier, minute_limit, hour_limit)
        except Exception as e:
            print(f"❌ Error creating API key: {e}")
            sys.exit(1)
    
    elif command == "list":
        list_api_keys()
    
    elif command == "deactivate":
        if len(sys.argv) < 3:
            print("❌ Client name is required")
            sys.exit(1)
        
        client_name = sys.argv[2]
        deactivate_api_key(client_name)
    
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)