from database import SessionLocal
from models import User

def check_user():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "jane2@example.com").first()
    if user:
        print(f"User found: {user.email}")
        print(f"Theme: {user.theme}")
        print(f"Content: {user.custom_content}")
    else:
        print("User not found")
    db.close()

if __name__ == "__main__":
    check_user()
