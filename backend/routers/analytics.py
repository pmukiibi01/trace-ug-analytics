"""
Analytics router for dashboard data and reporting
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, text
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
from pydantic import BaseModel

from database import get_db, CaseReport, VaccinationRecord, TemperatureLog, StockLevel, Facility, Alert
from routers.auth import get_current_user

router = APIRouter()

class DashboardSummary(BaseModel):
    total_facilities: int
    active_alerts: int
    total_cases_today: int
    total_vaccinations_today: int
    cold_chain_devices_online: int
    low_stock_items: int
    last_updated: datetime

class TrendData(BaseModel):
    date: date
    cases: int
    vaccinations: int
    alerts: int

class GeographicData(BaseModel):
    district: str
    latitude: Optional[float]
    longitude: Optional[float]
    cases: int
    vaccinations: int
    alerts: int
    facilities: int

@router.get("/dashboard-summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get dashboard summary data"""
    
    today = date.today()
    
    # Total facilities
    facilities_query = db.query(Facility).filter(Facility.is_active == True)
    if current_user.get("role") != "admin" and current_user.get("district"):
        facilities_query = facilities_query.filter(Facility.district == current_user["district"])
    total_facilities = facilities_query.count()
    
    # Active alerts
    alerts_query = db.query(Alert).filter(Alert.status == 'active')
    if current_user.get("role") != "admin" and current_user.get("district"):
        alerts_query = alerts_query.filter(Alert.district == current_user["district"])
    active_alerts = alerts_query.count()
    
    # Cases today
    cases_query = db.query(CaseReport).filter(CaseReport.date_reported == today)
    if current_user.get("role") != "admin" and current_user.get("district"):
        cases_query = cases_query.filter(CaseReport.district == current_user["district"])
    total_cases_today = cases_query.count()
    
    # Vaccinations today
    vaccinations_query = db.query(VaccinationRecord).filter(VaccinationRecord.vaccination_date == today)
    if current_user.get("role") != "admin" and current_user.get("district"):
        vaccinations_query = vaccinations_query.filter(VaccinationRecord.district == current_user["district"])
    total_vaccinations_today = vaccinations_query.count()
    
    # Cold chain devices online (devices with readings in last hour)
    last_hour = datetime.utcnow() - timedelta(hours=1)
    devices_query = db.query(func.distinct(TemperatureLog.device_id)).filter(
        TemperatureLog.recorded_at >= last_hour
    )
    if current_user.get("role") != "admin" and current_user.get("district"):
        devices_query = devices_query.join(Facility, TemperatureLog.facility_id == Facility.facility_id)
        devices_query = devices_query.filter(Facility.district == current_user["district"])
    cold_chain_devices_online = devices_query.count()
    
    # Low stock items
    stock_query = db.query(StockLevel).filter(
        StockLevel.current_stock <= StockLevel.minimum_stock
    )
    if current_user.get("role") != "admin" and current_user.get("district"):
        stock_query = stock_query.join(Facility, StockLevel.facility_id == Facility.facility_id)
        stock_query = stock_query.filter(Facility.district == current_user["district"])
    low_stock_items = stock_query.count()
    
    return DashboardSummary(
        total_facilities=total_facilities,
        active_alerts=active_alerts,
        total_cases_today=total_cases_today,
        total_vaccinations_today=total_vaccinations_today,
        cold_chain_devices_online=cold_chain_devices_online,
        low_stock_items=low_stock_items,
        last_updated=datetime.utcnow()
    )

@router.get("/trends", response_model=List[TrendData])
async def get_trends(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get trend data for the last N days"""
    
    start_date = date.today() - timedelta(days=days)
    
    # Get daily case counts
    cases_query = db.query(
        CaseReport.date_reported,
        func.count(CaseReport.id).label('count')
    ).filter(CaseReport.date_reported >= start_date)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        cases_query = cases_query.filter(CaseReport.district == current_user["district"])
    
    cases_data = cases_query.group_by(CaseReport.date_reported).all()
    
    # Get daily vaccination counts
    vaccinations_query = db.query(
        VaccinationRecord.vaccination_date,
        func.count(VaccinationRecord.id).label('count')
    ).filter(VaccinationRecord.vaccination_date >= start_date)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        vaccinations_query = vaccinations_query.filter(VaccinationRecord.district == current_user["district"])
    
    vaccinations_data = vaccinations_query.group_by(VaccinationRecord.vaccination_date).all()
    
    # Get daily alert counts
    alerts_query = db.query(
        func.date(Alert.created_at).label('date'),
        func.count(Alert.id).label('count')
    ).filter(Alert.created_at >= start_date)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        alerts_query = alerts_query.filter(Alert.district == current_user["district"])
    
    alerts_data = alerts_query.group_by(func.date(Alert.created_at)).all()
    
    # Combine data by date
    trend_dict = {}
    
    for case_data in cases_data:
        trend_dict[case_data.date_reported] = {
            'date': case_data.date_reported,
            'cases': case_data.count,
            'vaccinations': 0,
            'alerts': 0
        }
    
    for vac_data in vaccinations_data:
        if vac_data.vaccination_date in trend_dict:
            trend_dict[vac_data.vaccination_date]['vaccinations'] = vac_data.count
        else:
            trend_dict[vac_data.vaccination_date] = {
                'date': vac_data.vaccination_date,
                'cases': 0,
                'vaccinations': vac_data.count,
                'alerts': 0
            }
    
    for alert_data in alerts_data:
        alert_date = alert_data.date
        if alert_date in trend_dict:
            trend_dict[alert_date]['alerts'] = alert_data.count
        else:
            trend_dict[alert_date] = {
                'date': alert_date,
                'cases': 0,
                'vaccinations': 0,
                'alerts': alert_data.count
            }
    
    # Convert to list and sort by date
    trends = [TrendData(**data) for data in trend_dict.values()]
    trends.sort(key=lambda x: x.date)
    
    return trends

@router.get("/geographic-data", response_model=List[GeographicData])
async def get_geographic_data(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get geographic data for mapping"""
    
    start_date = date.today() - timedelta(days=days)
    
    # Get district data with coordinates
    districts_query = db.query(
        Facility.district,
        func.avg(Facility.latitude).label('avg_lat'),
        func.avg(Facility.longitude).label('avg_lng')
    ).filter(Facility.is_active == True)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        districts_query = districts_query.filter(Facility.district == current_user["district"])
    
    districts_data = districts_query.group_by(Facility.district).all()
    
    geographic_data = []
    
    for district_data in districts_data:
        district = district_data.district
        
        # Count cases
        cases_count = db.query(func.count(CaseReport.id)).filter(
            and_(
                CaseReport.district == district,
                CaseReport.date_reported >= start_date
            )
        ).scalar() or 0
        
        # Count vaccinations
        vaccinations_count = db.query(func.count(VaccinationRecord.id)).filter(
            and_(
                VaccinationRecord.district == district,
                VaccinationRecord.vaccination_date >= start_date
            )
        ).scalar() or 0
        
        # Count alerts
        alerts_count = db.query(func.count(Alert.id)).filter(
            and_(
                Alert.district == district,
                Alert.created_at >= start_date
            )
        ).scalar() or 0
        
        # Count facilities
        facilities_count = db.query(func.count(Facility.id)).filter(
            and_(
                Facility.district == district,
                Facility.is_active == True
            )
        ).scalar() or 0
        
        geographic_data.append(GeographicData(
            district=district,
            latitude=float(district_data.avg_lat) if district_data.avg_lat else None,
            longitude=float(district_data.avg_lng) if district_data.avg_lng else None,
            cases=cases_count,
            vaccinations=vaccinations_count,
            alerts=alerts_count,
            facilities=facilities_count
        ))
    
    return geographic_data

@router.get("/disease-analysis")
async def get_disease_analysis(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get disease analysis data"""
    
    start_date = date.today() - timedelta(days=days)
    
    # Disease statistics
    disease_stats = db.query(
        CaseReport.disease_code,
        func.count(CaseReport.id).label('total_cases'),
        func.sum(func.cast(CaseReport.lab_confirmed, db.Integer)).label('confirmed_cases'),
        func.count(func.case([(CaseReport.outcome == 'death', 1)], else_=None)).label('deaths'),
        func.count(func.distinct(CaseReport.district)).label('districts_affected'),
        func.avg(func.cast(CaseReport.date_reported - CaseReport.date_onset, db.Integer)).label('avg_days_to_report')
    ).filter(CaseReport.date_reported >= start_date)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        disease_stats = disease_stats.filter(CaseReport.district == current_user["district"])
    
    disease_results = disease_stats.group_by(CaseReport.disease_code).all()
    
    # Age group analysis
    age_analysis = db.query(
        CaseReport.age_group,
        func.count(CaseReport.id).label('count')
    ).filter(CaseReport.date_reported >= start_date)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        age_analysis = age_analysis.filter(CaseReport.district == current_user["district"])
    
    age_results = age_analysis.group_by(CaseReport.age_group).all()
    
    # Gender analysis
    gender_analysis = db.query(
        CaseReport.gender,
        func.count(CaseReport.id).label('count')
    ).filter(CaseReport.date_reported >= start_date)
    
    if current_user.get("role") != "admin" and current_user.get("district"):
        gender_analysis = gender_analysis.filter(CaseReport.district == current_user["district"])
    
    gender_results = gender_analysis.group_by(CaseReport.gender).all()
    
    return {
        "disease_statistics": [
            {
                "disease_code": result.disease_code,
                "total_cases": result.total_cases,
                "confirmed_cases": result.confirmed_cases,
                "deaths": result.deaths,
                "districts_affected": result.districts_affected,
                "avg_days_to_report": float(result.avg_days_to_report) if result.avg_days_to_report else None
            }
            for result in disease_results
        ],
        "age_analysis": [
            {
                "age_group": result.age_group,
                "count": result.count
            }
            for result in age_results if result.age_group
        ],
        "gender_analysis": [
            {
                "gender": result.gender,
                "count": result.count
            }
            for result in gender_results if result.gender
        ]
    }

@router.get("/performance-metrics")
async def get_performance_metrics(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get system performance metrics"""
    
    start_date = date.today() - timedelta(days=days)
    
    # Data completeness metrics
    total_cases = db.query(func.count(CaseReport.id)).filter(
        CaseReport.date_reported >= start_date
    ).scalar() or 0
    
    cases_with_lab = db.query(func.count(CaseReport.id)).filter(
        and_(
            CaseReport.date_reported >= start_date,
            CaseReport.lab_confirmed == True
        )
    ).scalar() or 0
    
    cases_with_outcome = db.query(func.count(CaseReport.id)).filter(
        and_(
            CaseReport.date_reported >= start_date,
            CaseReport.outcome.isnot(None)
        )
    ).scalar() or 0
    
    # Timeliness metrics
    timely_reports = db.query(func.count(CaseReport.id)).filter(
        and_(
            CaseReport.date_reported >= start_date,
            CaseReport.date_reported - CaseReport.date_onset <= 7  # Within 7 days
        )
    ).scalar() or 0
    
    # Alert response metrics
    total_alerts = db.query(func.count(Alert.id)).filter(
        Alert.created_at >= start_date
    ).scalar() or 0
    
    acknowledged_alerts = db.query(func.count(Alert.id)).filter(
        and_(
            Alert.created_at >= start_date,
            Alert.acknowledged_at.isnot(None)
        )
    ).scalar() or 0
    
    resolved_alerts = db.query(func.count(Alert.id)).filter(
        and_(
            Alert.created_at >= start_date,
            Alert.status == 'resolved'
        )
    ).scalar() or 0
    
    # Calculate percentages
    lab_completeness = (cases_with_lab / total_cases * 100) if total_cases > 0 else 0
    outcome_completeness = (cases_with_outcome / total_cases * 100) if total_cases > 0 else 0
    timeliness = (timely_reports / total_cases * 100) if total_cases > 0 else 0
    alert_acknowledgment = (acknowledged_alerts / total_alerts * 100) if total_alerts > 0 else 0
    alert_resolution = (resolved_alerts / total_alerts * 100) if total_alerts > 0 else 0
    
    return {
        "data_quality": {
            "total_cases": total_cases,
            "lab_completeness_percentage": round(lab_completeness, 2),
            "outcome_completeness_percentage": round(outcome_completeness, 2),
            "timeliness_percentage": round(timeliness, 2)
        },
        "alert_performance": {
            "total_alerts": total_alerts,
            "acknowledgment_rate_percentage": round(alert_acknowledgment, 2),
            "resolution_rate_percentage": round(alert_resolution, 2)
        },
        "system_health": {
            "period_days": days,
            "last_updated": datetime.utcnow()
        }
    }

@router.get("/export-data")
async def export_data(
    data_type: str = Query(..., regex="^(cases|vaccinations|stock|alerts|facilities)$"),
    format: str = Query("json", regex="^(json|csv)$"),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    district: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Export data for external use"""
    
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required for data export")
    
    # Set default date range if not provided
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=30)
    
    data = []
    
    if data_type == "cases":
        query = db.query(CaseReport).filter(
            CaseReport.date_reported >= start_date,
            CaseReport.date_reported <= end_date
        )
        if district:
            query = query.filter(CaseReport.district == district)
        records = query.all()
        data = [
            {
                "case_id": record.case_id,
                "facility_id": record.facility_id,
                "district": record.district,
                "disease_code": record.disease_code,
                "case_status": record.case_status,
                "age_group": record.age_group,
                "gender": record.gender,
                "date_onset": record.date_onset,
                "date_reported": record.date_reported,
                "lab_confirmed": record.lab_confirmed,
                "outcome": record.outcome
            }
            for record in records
        ]
    
    elif data_type == "vaccinations":
        query = db.query(VaccinationRecord).filter(
            VaccinationRecord.vaccination_date >= start_date,
            VaccinationRecord.vaccination_date <= end_date
        )
        if district:
            query = query.filter(VaccinationRecord.district == district)
        records = query.all()
        data = [
            {
                "record_id": record.record_id,
                "facility_id": record.facility_id,
                "district": record.district,
                "vaccine_code": record.vaccine_code,
                "vaccine_name": record.vaccine_name,
                "dose_number": record.dose_number,
                "age_group": record.age_group,
                "gender": record.gender,
                "vaccination_date": record.vaccination_date,
                "batch_number": record.batch_number,
                "expiry_date": record.expiry_date
            }
            for record in records
        ]
    
    elif data_type == "stock":
        query = db.query(StockLevel)
        if district:
            query = query.join(Facility, StockLevel.facility_id == Facility.facility_id)
            query = query.filter(Facility.district == district)
        records = query.all()
        data = [
            {
                "facility_id": record.facility_id,
                "commodity_code": record.commodity_code,
                "commodity_name": record.commodity_name,
                "current_stock": record.current_stock,
                "minimum_stock": record.minimum_stock,
                "maximum_stock": record.maximum_stock,
                "unit_of_measure": record.unit_of_measure,
                "last_updated": record.last_updated,
                "expiry_date": record.expiry_date,
                "batch_number": record.batch_number
            }
            for record in records
        ]
    
    elif data_type == "alerts":
        query = db.query(Alert).filter(
            Alert.created_at >= start_date,
            Alert.created_at <= end_date
        )
        if district:
            query = query.filter(Alert.district == district)
        records = query.all()
        data = [
            {
                "alert_type": record.alert_type,
                "severity": record.severity,
                "title": record.title,
                "description": record.description,
                "facility_id": record.facility_id,
                "district": record.district,
                "status": record.status,
                "created_at": record.created_at,
                "acknowledged_at": record.acknowledged_at,
                "acknowledged_by": record.acknowledged_by,
                "resolved_at": record.resolved_at
            }
            for record in records
        ]
    
    elif data_type == "facilities":
        query = db.query(Facility)
        if district:
            query = query.filter(Facility.district == district)
        records = query.all()
        data = [
            {
                "facility_id": record.facility_id,
                "facility_name": record.facility_name,
                "facility_type": record.facility_type,
                "district": record.district,
                "region": record.region,
                "latitude": float(record.latitude) if record.latitude else None,
                "longitude": float(record.longitude) if record.longitude else None,
                "contact_person": record.contact_person,
                "contact_phone": record.contact_phone,
                "contact_email": record.contact_email,
                "is_active": record.is_active
            }
            for record in records
        ]
    
    if format == "csv":
        # Convert to CSV format (simplified)
        import csv
        import io
        
        if not data:
            return {"message": "No data found for export"}
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        
        return {
            "format": "csv",
            "data_type": data_type,
            "record_count": len(data),
            "csv_data": output.getvalue()
        }
    
    return {
        "format": "json",
        "data_type": data_type,
        "record_count": len(data),
        "data": data
    }