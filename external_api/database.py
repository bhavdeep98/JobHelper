from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Use the same database URL as the backend for consistency
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/founder_platform")

# Validate that we're using the same database as the backend
logger.info(f"External API using database: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else 'local'}")

# Create engine with connection pooling for better performance
engine = create_engine(
    DATABASE_URL,
    # Connection pooling configuration
    poolclass=QueuePool,
    pool_size=10,                    # Number of connections to maintain in pool
    max_overflow=20,                 # Additional connections beyond pool_size
    pool_pre_ping=True,              # Validate connections before use
    pool_recycle=3600,               # Recycle connections after 1 hour
    pool_timeout=30,                 # Timeout when getting connection from pool
    # Performance optimizations
    echo=False,                      # Set to True for SQL debugging
    future=True,                     # Use SQLAlchemy 2.0 style
    connect_args={
        "connect_timeout": 10,       # Connection timeout
        "application_name": "external_api",  # For monitoring
    }
)

SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine,
    expire_on_commit=False  # Keep objects accessible after commit
)

Base = declarative_base()

def get_db():
    """
    Database dependency for FastAPI with improved error handling
    and connection management.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def get_db_health() -> dict:
    """
    Check database health and connection pool status.
    
    Returns:
        Dictionary with health information
    """
    try:
        # Test database connection
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            result.fetchone()
        
        # Get pool status
        pool = engine.pool
        pool_status = {
            "pool_size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
            "invalid": pool.invalid()
        }
        
        return {
            "status": "healthy",
            "database_url": DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else "unknown",
            "pool_status": pool_status
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }