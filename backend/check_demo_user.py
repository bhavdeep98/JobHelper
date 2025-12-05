from database import SessionLocal
from models import User

def check_demo_user():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "sam@example.com").first()
    if user:
        print(f"User: {user.name}")
        print(f"Theme: {user.theme}")
        print(f"Content Length: {len(user.custom_content) if user.custom_content else 0}")
        print(f"Content Preview: {user.custom_content[:50] if user.custom_content else 'None'}")
    else:
        print("User not found")
    db.close()

if __name__ == "__main__":
    check_demo_user()
