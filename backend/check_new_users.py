from database import SessionLocal
from models import User
from datetime import datetime, timedelta, timezone

def check_new_users():
    db = SessionLocal()
    
    # Get start of today (UTC)
    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    
    print(f"Checking for users created since: {start_of_day}")
    
    users = db.query(User).filter(User.created_at >= start_of_day).all()
    
    if users:
        print(f"\nFound {len(users)} new users:")
        for user in users:
            print(f"ID: {user.id}")
            print(f"Name: {user.name}")
            print(f"Email: {user.email}")
            print(f"Created At: {user.created_at}")
            print(f"Theme: {user.theme}")
            print("-" * 30)
    else:
        print("\nNo new users found today.")
        
    db.close()

if __name__ == "__main__":
    check_new_users()
