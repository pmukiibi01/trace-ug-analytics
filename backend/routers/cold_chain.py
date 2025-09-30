"""
Cold chain router for temperature monitoring and device management
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from decimal import Decimal

from database import get_db, TemperatureLog, Facility
from routers.auth import get_current_user

router = APIRouter()

class TemperatureLogCreate(BaseModel):
    device_id: str
    facility_id: str
    temperature_celsius: Decimal
    humidity_percent: Optional[Decimal] = None
    battery_level: Optional[int] = None

class TemperatureLogResponse(BaseModel):
    id: int
    device_id: str
    facility_id: str
    temperature_celsius: Decimal
    humidity_percent: Optional[Decimal]
    battery_level: Optional[int]
    recorded_at: datetime
    alert_triggered: bool
    alert_type: Optional[str]

    class Config:
        from_attributes = True

class TemperatureAlert(BaseModel):
    device_id: str
    facility_id: str
    temperature_celsius: Decimal
    threshold_min: Decimal
    threshold_max: Decimal
    alert_type: str
    severity: str
    recorded_at: datetime

class DeviceStatus(BaseModel):
    device_id: str
    facility_id: str
    last_reading: Optional[datetime]
    current_temperature: Optional[Decimal]
    battery_level: Optional[int]
    status: str  # online, offline, alert
    uptime_percentage: float

@router.post("/temperature-logs", response_model=TemperatureLogResponse)
async def create_temperature_log(
    temperature_log: TemperatureLogCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create a new temperature log entry"""
    
    # Check for temperature alerts
    alert_triggered = False
    alert_type = None
    
    # Define temperature thresholds (example values)
    min_temp = Decimal('2.0')  # 2°C
    max_temp = Decimal('8.0')  # 8°C
    
    if temperature_log.temperature_celsius < min_temp:
        alert_triggered = True
        alert_type = "low_temperature"
    elif temperature_log.temperature_celsius > max_temp:
        alert_triggered = True
        alert_type = "high_temperature"
    
    # Create temperature log
    db_log = TemperatureLog(
        device_id=temperature_log.device_id,
        facility_id=temperature_log.facility_id,
        temperature_celsius=temperature_log.temperature_celsius,
        humidity_percent=temperature_log.humidity_percent,
        battery_level=temperature_log.battery_level,
        alert_triggered=alert_triggered,
        alert_type=alert_type
    )
    
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    
    return db_log

@router.get("/temperature-logs", response_model=List[TemperatureLogResponse])
async def get_temperature_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    device_id: Optional[str] = None,
    facility_id: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    alerts_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get temperature logs with filtering options"""
    
    query = db.query(TemperatureLog)
    
    if device_id:
        query = query.filter(TemperatureLog.device_id == device_id)
    if facility_id:
        query = query.filter(TemperatureLog.facility_id == facility_id)
    if start_time:
        query = query.filter(TemperatureLog.recorded_at >= start_time)
    if end_time:
        query = query.filter(TemperatureLog.recorded_at <= end_time)
    if alerts_only:
        query = query.filter(TemperatureLog.alert_triggered == True)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        # Join with facilities to filter by district
        query = query.join(Facility, TemperatureLog.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    temperature_logs = query.order_by(desc(TemperatureLog.recorded_at)).offset(skip).limit(limit).all()
    return temperature_logs

@router.get("/alerts", response_model=List[TemperatureAlert])
async def get_temperature_alerts(
    hours: int = Query(24, ge=1, le=168),  # 1 hour to 1 week
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get temperature alerts for the last N hours"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(TemperatureLog).filter(
        and_(
            TemperatureLog.recorded_at >= start_time,
            TemperatureLog.alert_triggered == True
        )
    )
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.join(Facility, TemperatureLog.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    alerts = query.order_by(desc(TemperatureLog.recorded_at)).all()
    
    # Define temperature thresholds
    min_temp = Decimal('2.0')
    max_temp = Decimal('8.0')
    
    return [
        TemperatureAlert(
            device_id=alert.device_id,
            facility_id=alert.facility_id,
            temperature_celsius=alert.temperature_celsius,
            threshold_min=min_temp,
            threshold_max=max_temp,
            alert_type=alert.alert_type or "unknown",
            severity="high" if alert.temperature_celsius > max_temp or alert.temperature_celsius < min_temp else "medium",
            recorded_at=alert.recorded_at
        )
        for alert in alerts
    ]

@router.get("/device-status", response_model=List[DeviceStatus])
async def get_device_status(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get status of all cold chain monitoring devices"""
    
    # Get all unique devices
    devices_query = db.query(TemperatureLog.device_id, TemperatureLog.facility_id).distinct()
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        devices_query = devices_query.join(Facility, TemperatureLog.facility_id == Facility.facility_id)
        devices_query = devices_query.filter(Facility.district == current_user["district"])
    
    devices = devices_query.all()
    
    device_statuses = []
    
    for device in devices:
        # Get latest reading for this device
        latest_reading = db.query(TemperatureLog).filter(
            TemperatureLog.device_id == device.device_id
        ).order_by(desc(TemperatureLog.recorded_at)).first()
        
        # Get readings from last 24 hours
        yesterday = datetime.utcnow() - timedelta(hours=24)
        recent_readings = db.query(TemperatureLog).filter(
            and_(
                TemperatureLog.device_id == device.device_id,
                TemperatureLog.recorded_at >= yesterday
            )
        ).count()
        
        # Calculate uptime (simplified - assuming readings every 15 minutes)
        expected_readings = 24 * 4  # 24 hours * 4 readings per hour
        uptime_percentage = (recent_readings / expected_readings) * 100 if expected_readings > 0 else 0
        
        # Determine status
        status = "offline"
        if latest_reading:
            time_diff = datetime.utcnow() - latest_reading.recorded_at
            if time_diff.total_seconds() < 3600:  # Less than 1 hour
                status = "alert" if latest_reading.alert_triggered else "online"
            elif time_diff.total_seconds() < 86400:  # Less than 24 hours
                status = "warning"
        
        device_statuses.append(DeviceStatus(
            device_id=device.device_id,
            facility_id=device.facility_id,
            last_reading=latest_reading.recorded_at if latest_reading else None,
            current_temperature=latest_reading.temperature_celsius if latest_reading else None,
            battery_level=latest_reading.battery_level if latest_reading else None,
            status=status,
            uptime_percentage=min(100.0, uptime_percentage)
        ))
    
    return device_statuses

@router.get("/temperature-trends")
async def get_temperature_trends(
    device_id: Optional[str] = None,
    facility_id: Optional[str] = None,
    hours: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get temperature trends for analysis"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(TemperatureLog).filter(TemperatureLog.recorded_at >= start_time)
    
    if device_id:
        query = query.filter(TemperatureLog.device_id == device_id)
    if facility_id:
        query = query.filter(TemperatureLog.facility_id == facility_id)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.join(Facility, TemperatureLog.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    readings = query.order_by(TemperatureLog.recorded_at).all()
    
    # Calculate statistics
    if readings:
        temperatures = [float(r.temperature_celsius) for r in readings]
        avg_temp = sum(temperatures) / len(temperatures)
        min_temp = min(temperatures)
        max_temp = max(temperatures)
        
        # Count alerts
        alert_count = sum(1 for r in readings if r.alert_triggered)
        
        return {
            "device_id": device_id,
            "facility_id": facility_id,
            "period_hours": hours,
            "total_readings": len(readings),
            "average_temperature": round(avg_temp, 2),
            "min_temperature": min_temp,
            "max_temperature": max_temp,
            "alert_count": alert_count,
            "alert_percentage": round((alert_count / len(readings)) * 100, 2),
            "readings": [
                {
                    "timestamp": reading.recorded_at,
                    "temperature": float(reading.temperature_celsius),
                    "humidity": float(reading.humidity_percent) if reading.humidity_percent else None,
                    "battery_level": reading.battery_level,
                    "alert_triggered": reading.alert_triggered
                }
                for reading in readings[-100:]  # Last 100 readings for detailed view
            ]
        }
    
    return {
        "device_id": device_id,
        "facility_id": facility_id,
        "period_hours": hours,
        "total_readings": 0,
        "message": "No temperature readings found for the specified period"
    }