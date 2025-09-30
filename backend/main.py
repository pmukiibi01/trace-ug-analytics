"""
TRACE-UG Analytics Platform - Main FastAPI Application
Unified reporting and analytics for cold-chain and epidemiology data
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
import structlog
import uvicorn
from typing import Optional

from database import init_db
from routers import (
    epidemiology,
    immunization,
    cold_chain,
    inventory,
    facilities,
    alerts,
    analytics,
    auth,
    integrations
)
from config import settings

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

security = HTTPBearer(auto_error=False)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting TRACE-UG Analytics Platform")
    # Initialize database
    await init_db()
    yield
    logger.info("Shutting down TRACE-UG Analytics Platform")

# Create FastAPI application
app = FastAPI(
    title="TRACE-UG Analytics Platform",
    description="Unified reporting and analytics for cold-chain and epidemiology data in Uganda",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(epidemiology.router, prefix="/api/v1/epidemiology", tags=["Epidemiology"])
app.include_router(immunization.router, prefix="/api/v1/immunization", tags=["Immunization"])
app.include_router(cold_chain.router, prefix="/api/v1/cold-chain", tags=["Cold Chain"])
app.include_router(inventory.router, prefix="/api/v1/inventory", tags=["Inventory"])
app.include_router(facilities.router, prefix="/api/v1/facilities", tags=["Facilities"])
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
app.include_router(integrations.router, prefix="/api/v1/integrations", tags=["Integrations"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "TRACE-UG Analytics Platform",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "trace-ug-analytics",
        "version": "1.0.0"
    }

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    # This would integrate with prometheus_client
    return {"message": "Metrics endpoint - to be implemented with prometheus_client"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )