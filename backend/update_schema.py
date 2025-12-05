from database import engine
from sqlalchemy import text

def add_columns():
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE portfolio_company ADD COLUMN IF NOT EXISTS is_claimed BOOLEAN DEFAULT FALSE"))
        conn.execute(text("ALTER TABLE portfolio_company ADD COLUMN IF NOT EXISTS embedding JSON"))
        conn.commit()
        print("Columns added successfully.")

if __name__ == "__main__":
    add_columns()
