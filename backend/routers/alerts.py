"""
Alerts router for system-wide alert management
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel

from database import get_db, Alert
from routers.auth import get_current_user

router = APIRouter()

class AlertCreate(BaseModel):
    alert_type: str
    severity: str
    title: str
    description: Optional[str] = None
    facility_id: Optional[str] = None
    district: Optional[str] = None

class AlertResponse(BaseModel):
    id: int
    alert_type: str
    severity: str
    title: str
    description: Optional[str]
    facility_id: Optional[str]
    district: Optional[str]
    status: str
    created_at: datetime
    acknowledged_at: Optional[datetime]
    acknowledged_by: Optional[str]
    resolved_at: Optional[datetime]

    class Config:
        from_attributes = True

class AlertSummary(BaseModel):
    total_alerts: int
    active_alerts: int
    acknowledged_alerts: int
    resolved_alerts: int
    critical_alerts: int
    high_alerts: int
    medium_alerts: int
    low_alerts: int

@router.post("/alerts", response_model=AlertResponse)
async def create_alert(
    alert: AlertCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create a new alert"""
    
    # Create new alert
    db_alert = Alert(
        alert_type=alert.alert_type,
        severity=alert.severity,
        title=alert.title,
        description=alert.description,
        facility_id=alert.facility_id,
        district=alert.district,
        status='active'
    )
    
    db.add(db_alert)
    db.commit()
    db.refresh(db_alert)
    
    return db_alert

@router.get("/alerts", response_model=List[AlertResponse])
async def get_alerts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    alert_type: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    facility_id: Optional[str] = None,
    district: Optional[str] = None,
    hours: int = Query(24, ge=1, le=168),  # Last N hours
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get alerts with filtering options"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(Alert).filter(Alert.created_at >= start_time)
    
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    if severity:
        query = query.filter(Alert.severity == severity)
    if status:
        query = query.filter(Alert.status == status)
    if facility_id:
        query = query.filter(Alert.facility_id == facility_id)
    if district:
        query = query.filter(Alert.district == district)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Alert.district == current_user["district"])
    
    alerts = query.order_by(desc(Alert.created_at)).offset(skip).limit(limit).all()
    return alerts

@router.get("/alerts/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific alert"""
    
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and alert.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return alert

@router.put("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Acknowledge an alert"""
    
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and alert.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if alert.status == 'resolved':
        raise HTTPException(status_code=400, detail="Cannot acknowledge a resolved alert")
    
    alert.acknowledged_at = datetime.utcnow()
    alert.acknowledged_by = current_user["username"]
    
    # If alert was active, keep it active after acknowledgment
    # Only change status if it was already acknowledged
    
    db.commit()
    db.refresh(alert)
    
    return alert

@router.put("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Resolve an alert"""
    
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and alert.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    alert.status = 'resolved'
    alert.resolved_at = datetime.utcnow()
    
    db.commit()
    db.refresh(alert)
    
    return alert

@router.get("/alert-summary", response_model=AlertSummary)
async def get_alert_summary(
    hours: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get alert summary for the last N hours"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(Alert).filter(Alert.created_at >= start_time)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Alert.district == current_user["district"])
    
    alerts = query.all()
    
    total_alerts = len(alerts)
    active_alerts = sum(1 for a in alerts if a.status == 'active')
    acknowledged_alerts = sum(1 for a in alerts if a.acknowledged_at and a.status != 'resolved')
    resolved_alerts = sum(1 for a in alerts if a.status == 'resolved')
    
    critical_alerts = sum(1 for a in alerts if a.severity == 'critical')
    high_alerts = sum(1 for a in alerts if a.severity == 'high')
    medium_alerts = sum(1 for a in alerts if a.severity == 'medium')
    low_alerts = sum(1 for a in alerts if a.severity == 'low')
    
    return AlertSummary(
        total_alerts=total_alerts,
        active_alerts=active_alerts,
        acknowledged_alerts=acknowledged_alerts,
        resolved_alerts=resolved_alerts,
        critical_alerts=critical_alerts,
        high_alerts=high_alerts,
        medium_alerts=medium_alerts,
        low_alerts=low_alerts
    )

@router.get("/alerts/by-type")
async def get_alerts_by_type(
    hours: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get alerts grouped by type"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(
        Alert.alert_type,
        func.count(Alert.id).label('count'),
        func.sum(func.case([(Alert.severity == 'critical', 1)], else_=0)).label('critical_count'),
        func.sum(func.case([(Alert.severity == 'high', 1)], else_=0)).label('high_count'),
        func.sum(func.case([(Alert.severity == 'medium', 1)], else_=0)).label('medium_count'),
        func.sum(func.case([(Alert.severity == 'low', 1)], else_=0)).label('low_count'),
        func.sum(func.case([(Alert.status == 'active', 1)], else_=0)).label('active_count')
    ).filter(Alert.created_at >= start_time)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Alert.district == current_user["district"])
    
    results = query.group_by(Alert.alert_type).all()
    
    return [
        {
            "alert_type": result.alert_type,
            "total_count": result.count,
            "critical_count": result.critical_count,
            "high_count": result.high_count,
            "medium_count": result.medium_count,
            "low_count": result.low_count,
            "active_count": result.active_count
        }
        for result in results
    ]

@router.get("/alerts/by-district")
async def get_alerts_by_district(
    hours: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get alerts grouped by district"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(
        Alert.district,
        func.count(Alert.id).label('count'),
        func.sum(func.case([(Alert.severity == 'critical', 1)], else_=0)).label('critical_count'),
        func.sum(func.case([(Alert.severity == 'high', 1)], else_=0)).label('high_count'),
        func.sum(func.case([(Alert.status == 'active', 1)], else_=0)).label('active_count')
    ).filter(Alert.created_at >= start_time)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Alert.district == current_user["district"])
    
    results = query.group_by(Alert.district).order_by(desc('count')).all()
    
    return [
        {
            "district": result.district,
            "total_count": result.count,
            "critical_count": result.critical_count,
            "high_count": result.high_count,
            "active_count": result.active_count
        }
        for result in results
    ]

@router.delete("/alerts/{alert_id}")
async def delete_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Delete an alert (admin only)"""
    
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    db.delete(alert)
    db.commit()
    
    return {"message": "Alert deleted successfully"}