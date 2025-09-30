"""
Immunization router for vaccination records and coverage tracking
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, date, timedelta
from pydantic import BaseModel

from database import get_db, VaccinationRecord, Facility
from routers.auth import get_current_user

router = APIRouter()

class VaccinationRecordCreate(BaseModel):
    record_id: str
    facility_id: str
    district: str
    vaccine_code: str
    vaccine_name: str
    dose_number: int
    age_group: Optional[str] = None
    gender: Optional[str] = None
    vaccination_date: date
    batch_number: Optional[str] = None
    expiry_date: Optional[date] = None

class VaccinationRecordResponse(BaseModel):
    id: int
    record_id: str
    facility_id: str
    district: str
    vaccine_code: str
    vaccine_name: str
    dose_number: int
    age_group: Optional[str]
    gender: Optional[str]
    vaccination_date: date
    batch_number: Optional[str]
    expiry_date: Optional[date]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class VaccineCoverage(BaseModel):
    vaccine_code: str
    vaccine_name: str
    total_doses: int
    coverage_rate: float
    districts_covered: int
    last_vaccination: Optional[datetime]

class DistrictCoverage(BaseModel):
    district: str
    vaccines_available: List[str]
    total_vaccinations: int
    last_vaccination: Optional[datetime]

@router.post("/vaccination-records", response_model=VaccinationRecordResponse)
async def create_vaccination_record(
    vaccination_record: VaccinationRecordCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create a new vaccination record"""
    
    # Check if record already exists
    existing_record = db.query(VaccinationRecord).filter(
        VaccinationRecord.record_id == vaccination_record.record_id
    ).first()
    if existing_record:
        raise HTTPException(status_code=400, detail="Vaccination record already exists")
    
    # Create new vaccination record
    db_record = VaccinationRecord(**vaccination_record.dict())
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    
    return db_record

@router.get("/vaccination-records", response_model=List[VaccinationRecordResponse])
async def get_vaccination_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    district: Optional[str] = None,
    vaccine_code: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get vaccination records with filtering options"""
    
    query = db.query(VaccinationRecord)
    
    if district:
        query = query.filter(VaccinationRecord.district == district)
    if vaccine_code:
        query = query.filter(VaccinationRecord.vaccine_code == vaccine_code)
    if start_date:
        query = query.filter(VaccinationRecord.vaccination_date >= start_date)
    if end_date:
        query = query.filter(VaccinationRecord.vaccination_date <= end_date)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(VaccinationRecord.district == current_user["district"])
    
    vaccination_records = query.order_by(desc(VaccinationRecord.vaccination_date)).offset(skip).limit(limit).all()
    return vaccination_records

@router.get("/vaccination-records/{record_id}", response_model=VaccinationRecordResponse)
async def get_vaccination_record(
    record_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific vaccination record"""
    
    vaccination_record = db.query(VaccinationRecord).filter(
        VaccinationRecord.record_id == record_id
    ).first()
    if not vaccination_record:
        raise HTTPException(status_code=404, detail="Vaccination record not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and vaccination_record.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return vaccination_record

@router.get("/vaccine-coverage", response_model=List[VaccineCoverage])
async def get_vaccine_coverage(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get vaccine coverage summary for the last N days"""
    
    start_date = date.today() - timedelta(days=days)
    
    query = db.query(VaccinationRecord).filter(VaccinationRecord.vaccination_date >= start_date)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(VaccinationRecord.district == current_user["district"])
    
    # Group by vaccine
    vaccine_stats = db.query(
        VaccinationRecord.vaccine_code,
        VaccinationRecord.vaccine_name,
        func.count(VaccinationRecord.id).label('total_doses'),
        func.count(func.distinct(VaccinationRecord.district)).label('districts_covered'),
        func.max(VaccinationRecord.vaccination_date).label('last_vaccination')
    ).filter(VaccinationRecord.vaccination_date >= start_date)
    
    # Apply user district filter
    if current_user.get("role") != "admin" and current_user.get("district"):
        vaccine_stats = vaccine_stats.filter(VaccinationRecord.district == current_user["district"])
    
    results = vaccine_stats.group_by(
        VaccinationRecord.vaccine_code, 
        VaccinationRecord.vaccine_name
    ).all()
    
    # Calculate coverage rates (simplified - in real scenario would use population data)
    coverage_data = []
    for result in results:
        # Simplified coverage calculation
        coverage_rate = min(100.0, (result.total_doses / 1000) * 100)  # Assuming 1000 as baseline
        
        coverage_data.append(VaccineCoverage(
            vaccine_code=result.vaccine_code,
            vaccine_name=result.vaccine_name,
            total_doses=result.total_doses,
            coverage_rate=coverage_rate,
            districts_covered=result.districts_covered,
            last_vaccination=result.last_vaccination
        ))
    
    return coverage_data

@router.get("/district-coverage", response_model=List[DistrictCoverage])
async def get_district_coverage(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get district coverage summary for the last N days"""
    
    start_date = date.today() - timedelta(days=days)
    
    query = db.query(VaccinationRecord).filter(VaccinationRecord.vaccination_date >= start_date)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(VaccinationRecord.district == current_user["district"])
    
    # Group by district
    district_stats = db.query(
        VaccinationRecord.district,
        func.array_agg(func.distinct(VaccinationRecord.vaccine_code)).label('vaccines_available'),
        func.count(VaccinationRecord.id).label('total_vaccinations'),
        func.max(VaccinationRecord.vaccination_date).label('last_vaccination')
    ).filter(VaccinationRecord.vaccination_date >= start_date)
    
    # Apply user district filter
    if current_user.get("role") != "admin" and current_user.get("district"):
        district_stats = district_stats.filter(VaccinationRecord.district == current_user["district"])
    
    results = district_stats.group_by(VaccinationRecord.district).all()
    
    return [
        DistrictCoverage(
            district=result.district,
            vaccines_available=result.vaccines_available,
            total_vaccinations=result.total_vaccinations,
            last_vaccination=result.last_vaccination
        )
        for result in results
    ]

@router.get("/expiring-vaccines")
async def get_expiring_vaccines(
    days_ahead: int = Query(30, ge=1, le=180),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get vaccines expiring in the next N days"""
    
    expiry_date = date.today() + timedelta(days=days_ahead)
    
    query = db.query(VaccinationRecord).filter(
        VaccinationRecord.expiry_date <= expiry_date,
        VaccinationRecord.expiry_date >= date.today()
    )
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(VaccinationRecord.district == current_user["district"])
    
    expiring_vaccines = query.order_by(VaccinationRecord.expiry_date).all()
    
    return [
        {
            "record_id": record.record_id,
            "vaccine_name": record.vaccine_name,
            "batch_number": record.batch_number,
            "expiry_date": record.expiry_date,
            "district": record.district,
            "facility_id": record.facility_id,
            "days_until_expiry": (record.expiry_date - date.today()).days
        }
        for record in expiring_vaccines
    ]