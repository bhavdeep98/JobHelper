from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import os
import logging
import time
import uuid
from dotenv import load_dotenv

from database import get_db, engine
from models import Base
from middleware.combined import combined_middleware
from middleware.exception_handlers import setup_exception_handlers
from config import settings
from utils.smithy_generator import setup_smithy_documentation

# Load environment variables
load_dotenv()

# Configure structured JSON logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add extra fields if present
        if hasattr(record, 'correlation_id'):
            log_entry["correlation_id"] = record.correlation_id
        
        if hasattr(record, 'event_type'):
            log_entry["event_type"] = record.event_type
        
        if hasattr(record, 'structured_log') and record.structured_log:
            # Add all extra attributes for structured logs
            for key, value in record.__dict__.items():
                if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 
                              'filename', 'module', 'lineno', 'funcName', 'created', 
                              'msecs', 'relativeCreated', 'thread', 'threadName', 
                              'processName', 'process', 'getMessage', 'exc_info', 
                              'exc_text', 'stack_info', 'structured_log']:
                    log_entry[key] = value
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry, default=str)

# Configure root logger with JSON formatting
root_logger = logging.getLogger()
root_logger.setLevel(getattr(logging, os.getenv("LOG_LEVEL", "INFO")))

# Remove default handlers
for handler in root_logger.handlers[:]:
    root_logger.removeHandler(handler)

# Add JSON handler
json_handler = logging.StreamHandler()
json_handler.setFormatter(JSONFormatter())
root_logger.addHandler(json_handler)

# Configure specific loggers
logger = logging.getLogger(__name__)

# Configure uvicorn loggers to use JSON format
uvicorn_logger = logging.getLogger("uvicorn")
uvicorn_access_logger = logging.getLogger("uvicorn.access")
for uvicorn_log in [uvicorn_logger, uvicorn_access_logger]:
    uvicorn_log.handlers = []
    uvicorn_log.addHandler(json_handler)
    uvicorn_log.propagate = False

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting External API service...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created/verified")
    
    # Initialize cache service
    try:
        from services.cache_service import cache_service
        if cache_service.health_check():
            logger.info("Cache service initialized successfully")
        else:
            logger.warning("Cache service initialization failed - running without cache")
    except Exception as e:
        logger.error(f"Failed to initialize cache service: {e}")
    
    # Log startup completion
    logger.info("External API service startup completed")
    
    yield
    
    # Shutdown
    logger.info("Shutting down External API service...")
    
    # Cleanup cache connections if needed
    try:
        from services.cache_service import cache_service
        if hasattr(cache_service, 'redis_pool') and cache_service.redis_pool:
            cache_service.redis_pool.disconnect()
            logger.info("Cache service connections closed")
    except Exception as e:
        logger.error(f"Error during cache service cleanup: {e}")
    
    logger.info("External API service shutdown completed")

# Create FastAPI application
app = FastAPI(
    title="JobHelper External API",
    description="External API for third-party access to JobHelper's matching capabilities",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,  # Disable default docs, we'll use Smithy-generated ones
    redoc_url=None  # Disable default redoc, we'll use Smithy-generated ones
)

# Set up comprehensive exception handlers
setup_exception_handlers(app)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Add trusted host middleware for security
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )

# Add combined authentication, rate limiting, and logging middleware
@app.middleware("http")
async def process_request(request: Request, call_next):
    """Process requests through combined middleware"""
    # Generate correlation ID for request tracing
    correlation_id = str(uuid.uuid4())
    request.state.correlation_id = correlation_id
    
    return await combined_middleware(request, call_next)



# Include API routers
from routers import matching, feedback, async_operations, health, documentation, integration

app.include_router(matching.router)
app.include_router(feedback.router)
app.include_router(async_operations.router)
app.include_router(health.router)
app.include_router(documentation.router)
app.include_router(integration.router)

# Set up Smithy-based documentation
setup_smithy_documentation(app)

# Root endpoint
@app.get("/")
async def root():
    """API root endpoint with basic information"""
    return {
        "message": "JobHelper External API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health",
        "endpoints": {
            "resume_matching": "/v1/match/resume",
            "job_search": "/v1/search/jobs",
            "feedback": "/v1/feedback",
            "async_status": "/v1/status/{request_id}",
            "health_detailed": "/health/detailed"
        },
        "documentation": {
            "interactive_docs": "/docs/",
            "swagger_ui": "/docs/swagger",
            "redoc": "/docs/redoc",
            "openapi_spec": "/docs/openapi.json",
            "smithy_idl": "/docs/smithy"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,  # Different port from main backend
        reload=os.getenv("ENVIRONMENT") == "development"
    )