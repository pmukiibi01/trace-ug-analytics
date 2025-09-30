"""
Database configuration and models for TRACE-UG Analytics Platform
"""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, DECIMAL, Date, ForeignKey
from geoalchemy2 import Geometry
from datetime import datetime
import asyncpg
import asyncio
from typing import AsyncGenerator

from config import settings

# Create SQLAlchemy engine
engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_recycle=300
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()

# Database dependency
def get_db() -> AsyncGenerator[Session, None]:
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def init_db():
    """Initialize database connection and create tables"""
    try:
        # Test database connection
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        print("✅ Database connection successful")
        
        # Create tables if they don't exist
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables created/verified")
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        raise

# Database Models
class Facility(Base):
    __tablename__ = "facilities"
    
    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(String(50), unique=True, index=True, nullable=False)
    facility_name = Column(String(200), nullable=False)
    facility_type = Column(String(50), nullable=False)
    district = Column(String(100), nullable=False)
    region = Column(String(100), nullable=False)
    latitude = Column(DECIMAL(10, 8))
    longitude = Column(DECIMAL(11, 8))
    location = Column(Geometry('POINT', srid=4326))
    contact_person = Column(String(100))
    contact_phone = Column(String(20))
    contact_email = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CaseReport(Base):
    __tablename__ = "case_reports"
    __table_args__ = {'schema': 'epidemiology'}
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(50), unique=True, nullable=False)
    facility_id = Column(String(50), nullable=False)
    district = Column(String(100), nullable=False)
    disease_code = Column(String(20), nullable=False)
    case_status = Column(String(20), nullable=False)
    age_group = Column(String(20))
    gender = Column(String(10))
    date_onset = Column(Date)
    date_reported = Column(Date, nullable=False)
    lab_confirmed = Column(Boolean, default=False)
    outcome = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class VaccinationRecord(Base):
    __tablename__ = "vaccination_records"
    __table_args__ = {'schema': 'immunization'}
    
    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(String(50), unique=True, nullable=False)
    facility_id = Column(String(50), nullable=False)
    district = Column(String(100), nullable=False)
    vaccine_code = Column(String(20), nullable=False)
    vaccine_name = Column(String(100), nullable=False)
    dose_number = Column(Integer, nullable=False)
    age_group = Column(String(20))
    gender = Column(String(10))
    vaccination_date = Column(Date, nullable=False)
    batch_number = Column(String(50))
    expiry_date = Column(Date)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TemperatureLog(Base):
    __tablename__ = "temperature_logs"
    __table_args__ = {'schema': 'cold_chain'}
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(50), nullable=False)
    facility_id = Column(String(50), nullable=False)
    temperature_celsius = Column(DECIMAL(5, 2), nullable=False)
    humidity_percent = Column(DECIMAL(5, 2))
    battery_level = Column(Integer)
    recorded_at = Column(DateTime, default=datetime.utcnow)
    alert_triggered = Column(Boolean, default=False)
    alert_type = Column(String(50))

class StockLevel(Base):
    __tablename__ = "stock_levels"
    __table_args__ = {'schema': 'inventory'}
    
    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(String(50), nullable=False)
    commodity_code = Column(String(50), nullable=False)
    commodity_name = Column(String(100), nullable=False)
    current_stock = Column(Integer, nullable=False)
    minimum_stock = Column(Integer, nullable=False)
    maximum_stock = Column(Integer, nullable=False)
    unit_of_measure = Column(String(20))
    last_updated = Column(DateTime, default=datetime.utcnow)
    expiry_date = Column(Date)
    batch_number = Column(String(50))

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    facility_id = Column(String(50))
    district = Column(String(100))
    status = Column(String(20), default='active')
    created_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime)
    acknowledged_by = Column(String(100))
    resolved_at = Column(DateTime)