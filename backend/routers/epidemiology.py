"""
Epidemiology router for case reports and disease surveillance
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, date, timedelta
from pydantic import BaseModel

from database import get_db, CaseReport, Facility
from routers.auth import get_current_user

router = APIRouter()

class CaseReportCreate(BaseModel):
    case_id: str
    facility_id: str
    district: str
    disease_code: str
    case_status: str
    age_group: Optional[str] = None
    gender: Optional[str] = None
    date_onset: Optional[date] = None
    date_reported: date
    lab_confirmed: bool = False
    outcome: Optional[str] = None

class CaseReportResponse(BaseModel):
    id: int
    case_id: str
    facility_id: str
    district: str
    disease_code: str
    case_status: str
    age_group: Optional[str]
    gender: Optional[str]
    date_onset: Optional[date]
    date_reported: date
    lab_confirmed: bool
    outcome: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class DiseaseSummary(BaseModel):
    disease_code: str
    total_cases: int
    confirmed_cases: int
    deaths: int
    districts_affected: int
    last_reported: Optional[datetime]

class DistrictSummary(BaseModel):
    district: str
    total_cases: int
    diseases: List[str]
    last_reported: Optional[datetime]

@router.post("/case-reports", response_model=CaseReportResponse)
async def create_case_report(
    case_report: CaseReportCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create a new case report"""
    
    # Check if case already exists
    existing_case = db.query(CaseReport).filter(CaseReport.case_id == case_report.case_id).first()
    if existing_case:
        raise HTTPException(status_code=400, detail="Case report already exists")
    
    # Create new case report
    db_case = CaseReport(**case_report.dict())
    db.add(db_case)
    db.commit()
    db.refresh(db_case)
    
    return db_case

@router.get("/case-reports", response_model=List[CaseReportResponse])
async def get_case_reports(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    district: Optional[str] = None,
    disease_code: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get case reports with filtering options"""
    
    query = db.query(CaseReport)
    
    if district:
        query = query.filter(CaseReport.district == district)
    if disease_code:
        query = query.filter(CaseReport.disease_code == disease_code)
    if start_date:
        query = query.filter(CaseReport.date_reported >= start_date)
    if end_date:
        query = query.filter(CaseReport.date_reported <= end_date)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(CaseReport.district == current_user["district"])
    
    case_reports = query.order_by(desc(CaseReport.date_reported)).offset(skip).limit(limit).all()
    return case_reports

@router.get("/case-reports/{case_id}", response_model=CaseReportResponse)
async def get_case_report(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific case report"""
    
    case_report = db.query(CaseReport).filter(CaseReport.case_id == case_id).first()
    if not case_report:
        raise HTTPException(status_code=404, detail="Case report not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and case_report.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return case_report

@router.get("/disease-summary", response_model=List[DiseaseSummary])
async def get_disease_summary(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get disease summary for the last N days"""
    
    start_date = date.today() - timedelta(days=days)
    
    query = db.query(CaseReport).filter(CaseReport.date_reported >= start_date)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(CaseReport.district == current_user["district"])
    
    # Group by disease code
    disease_stats = db.query(
        CaseReport.disease_code,
        func.count(CaseReport.id).label('total_cases'),
        func.sum(func.cast(CaseReport.lab_confirmed, db.Integer)).label('confirmed_cases'),
        func.count(func.case([(CaseReport.outcome == 'death', 1)], else_=None)).label('deaths'),
        func.count(func.distinct(CaseReport.district)).label('districts_affected'),
        func.max(CaseReport.date_reported).label('last_reported')
    ).filter(CaseReport.date_reported >= start_date)
    
    # Apply user district filter
    if current_user.get("role") != "admin" and current_user.get("district"):
        disease_stats = disease_stats.filter(CaseReport.district == current_user["district"])
    
    results = disease_stats.group_by(CaseReport.disease_code).all()
    
    return [
        DiseaseSummary(
            disease_code=result.disease_code,
            total_cases=result.total_cases,
            confirmed_cases=result.confirmed_cases,
            deaths=result.deaths,
            districts_affected=result.districts_affected,
            last_reported=result.last_reported
        )
        for result in results
    ]

@router.get("/district-summary", response_model=List[DistrictSummary])
async def get_district_summary(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get district summary for the last N days"""
    
    start_date = date.today() - timedelta(days=days)
    
    query = db.query(CaseReport).filter(CaseReport.date_reported >= start_date)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(CaseReport.district == current_user["district"])
    
    # Group by district
    district_stats = db.query(
        CaseReport.district,
        func.count(CaseReport.id).label('total_cases'),
        func.array_agg(func.distinct(CaseReport.disease_code)).label('diseases'),
        func.max(CaseReport.date_reported).label('last_reported')
    ).filter(CaseReport.date_reported >= start_date)
    
    # Apply user district filter
    if current_user.get("role") != "admin" and current_user.get("district"):
        district_stats = district_stats.filter(CaseReport.district == current_user["district"])
    
    results = district_stats.group_by(CaseReport.district).all()
    
    return [
        DistrictSummary(
            district=result.district,
            total_cases=result.total_cases,
            diseases=result.diseases,
            last_reported=result.last_reported
        )
        for result in results
    ]

@router.get("/alerts")
async def get_epidemiology_alerts(
    days: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get epidemiology alerts for unusual patterns"""
    
    start_date = date.today() - timedelta(days=days)
    
    # Find districts with unusually high case counts
    alerts = []
    
    # Get average cases per district for the period
    district_avg = db.query(
        CaseReport.district,
        func.count(CaseReport.id).label('case_count')
    ).filter(CaseReport.date_reported >= start_date)
    
    # Apply user district filter
    if current_user.get("role") != "admin" and current_user.get("district"):
        district_avg = district_avg.filter(CaseReport.district == current_user["district"])
    
    district_avg = district_avg.group_by(CaseReport.district).all()
    
    if district_avg:
        avg_cases = sum(result.case_count for result in district_avg) / len(district_avg)
        
        # Find districts with more than 2x average
        for result in district_avg:
            if result.case_count > avg_cases * 2:
                alerts.append({
                    "type": "high_case_count",
                    "severity": "warning",
                    "title": f"High case count in {result.district}",
                    "description": f"{result.case_count} cases reported in the last {days} days (average: {avg_cases:.1f})",
                    "district": result.district,
                    "created_at": datetime.utcnow()
                })
    
    return {"alerts": alerts}