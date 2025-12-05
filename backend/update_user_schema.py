from database import engine
from sqlalchemy import text

def add_user_columns():
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS portfolio_url VARCHAR"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS resume_url VARCHAR"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS custom_content TEXT"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS theme VARCHAR DEFAULT 'modern'"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS scraped_data TEXT"))
        conn.commit()
        print("User columns added successfully.")

if __name__ == "__main__":
    add_user_columns()
