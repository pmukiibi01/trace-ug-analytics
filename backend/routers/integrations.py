"""
Integration router for external system connections
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime, date, timedelta
from pydantic import BaseModel

from database import get_db, CaseReport, VaccinationRecord
from routers.auth import get_current_user
from services.dhis2_service import DHIS2Service

router = APIRouter()

class SyncRequest(BaseModel):
    data_type: str  # "epidemiology", "immunization", "both"
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    facility_ids: Optional[List[str]] = None

class SyncStatus(BaseModel):
    sync_id: str
    status: str  # "running", "completed", "failed"
    data_type: str
    records_processed: int
    records_synced: int
    errors: List[str]
    started_at: datetime
    completed_at: Optional[datetime]

@router.get("/dhis2/connection-test")
async def test_dhis2_connection(current_user: dict = Depends(get_current_user)):
    """Test connection to DHIS2"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    async with DHIS2Service() as dhis2:
        is_connected = await dhis2.test_connection()
        
        if is_connected:
            return {
                "status": "connected",
                "message": "Successfully connected to DHIS2",
                "timestamp": datetime.utcnow()
            }
        else:
            raise HTTPException(
                status_code=503,
                detail="Failed to connect to DHIS2"
            )

@router.get("/dhis2/organisations")
async def get_dhis2_organisations(
    level: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get organisation units from DHIS2"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    async with DHIS2Service() as dhis2:
        organisations = await dhis2.get_organisations(level=level)
        
        return {
            "organisations": organisations,
            "count": len(organisations),
            "timestamp": datetime.utcnow()
        }

@router.get("/dhis2/data-elements")
async def get_dhis2_data_elements(current_user: dict = Depends(get_current_user)):
    """Get data elements from DHIS2"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    async with DHIS2Service() as dhis2:
        data_elements = await dhis2.get_data_elements()
        
        return {
            "data_elements": data_elements,
            "count": len(data_elements),
            "timestamp": datetime.utcnow()
        }

@router.get("/dhis2/indicators")
async def get_dhis2_indicators(current_user: dict = Depends(get_current_user)):
    """Get indicators from DHIS2"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    async with DHIS2Service() as dhis2:
        indicators = await dhis2.get_indicators()
        
        return {
            "indicators": indicators,
            "count": len(indicators),
            "timestamp": datetime.utcnow()
        }

@router.post("/dhis2/sync")
async def sync_data_to_dhis2(
    sync_request: SyncRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Sync data to DHIS2"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Generate sync ID
    sync_id = f"sync_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    
    # Add background task
    background_tasks.add_task(
        perform_dhis2_sync,
        sync_id,
        sync_request,
        db
    )
    
    return {
        "sync_id": sync_id,
        "status": "started",
        "message": "Sync process started",
        "timestamp": datetime.utcnow()
    }

@router.get("/dhis2/sync/{sync_id}")
async def get_sync_status(
    sync_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get sync status"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # In a real implementation, this would check a database table
    # For now, return a mock status
    return {
        "sync_id": sync_id,
        "status": "completed",
        "data_type": "epidemiology",
        "records_processed": 100,
        "records_synced": 95,
        "errors": [],
        "started_at": datetime.utcnow() - timedelta(minutes=5),
        "completed_at": datetime.utcnow()
    }

@router.get("/dhis2/analytics")
async def get_dhis2_analytics(
    dx: str,
    ou: str,
    pe: str,
    aggregation_type: str = "SUM",
    current_user: dict = Depends(get_current_user)
):
    """Get analytics data from DHIS2"""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    async with DHIS2Service() as dhis2:
        analytics_data = await dhis2.get_analytics_data(
            dx=dx,
            ou=ou,
            pe=pe,
            aggregation_type=aggregation_type
        )
        
        return {
            "analytics_data": analytics_data,
            "parameters": {
                "dx": dx,
                "ou": ou,
                "pe": pe,
                "aggregation_type": aggregation_type
            },
            "timestamp": datetime.utcnow()
        }

async def perform_dhis2_sync(
    sync_id: str,
    sync_request: SyncRequest,
    db: Session
):
    """Background task to perform DHIS2 sync"""
    try:
        # Set default date range if not provided
        if not sync_request.end_date:
            sync_request.end_date = date.today()
        if not sync_request.start_date:
            sync_request.start_date = sync_request.end_date - timedelta(days=30)
        
        async with DHIS2Service() as dhis2:
            records_processed = 0
            records_synced = 0
            errors = []
            
            # Sync epidemiology data
            if sync_request.data_type in ["epidemiology", "both"]:
                try:
                    # Get case reports
                    query = db.query(CaseReport).filter(
                        CaseReport.date_reported >= sync_request.start_date,
                        CaseReport.date_reported <= sync_request.end_date
                    )
                    
                    if sync_request.facility_ids:
                        query = query.filter(CaseReport.facility_id.in_(sync_request.facility_ids))
                    
                    case_reports = query.all()
                    records_processed += len(case_reports)
                    
                    # Convert to dict format
                    case_data = [
                        {
                            "case_id": case.case_id,
                            "facility_id": case.facility_id,
                            "district": case.district,
                            "disease_code": case.disease_code,
                            "date_reported": case.date_reported.isoformat()
                        }
                        for case in case_reports
                    ]
                    
                    # Sync to DHIS2
                    if await dhis2.sync_epidemiology_data(case_data):
                        records_synced += len(case_data)
                    else:
                        errors.append("Failed to sync epidemiology data")
                
                except Exception as e:
                    errors.append(f"Epidemiology sync error: {str(e)}")
            
            # Sync immunization data
            if sync_request.data_type in ["immunization", "both"]:
                try:
                    # Get vaccination records
                    query = db.query(VaccinationRecord).filter(
                        VaccinationRecord.vaccination_date >= sync_request.start_date,
                        VaccinationRecord.vaccination_date <= sync_request.end_date
                    )
                    
                    if sync_request.facility_ids:
                        query = query.filter(VaccinationRecord.facility_id.in_(sync_request.facility_ids))
                    
                    vaccination_records = query.all()
                    records_processed += len(vaccination_records)
                    
                    # Convert to dict format
                    vaccine_data = [
                        {
                            "record_id": record.record_id,
                            "facility_id": record.facility_id,
                            "district": record.district,
                            "vaccine_code": record.vaccine_code,
                            "vaccination_date": record.vaccination_date.isoformat()
                        }
                        for record in vaccination_records
                    ]
                    
                    # Sync to DHIS2
                    if await dhis2.sync_immunization_data(vaccine_data):
                        records_synced += len(vaccine_data)
                    else:
                        errors.append("Failed to sync immunization data")
                
                except Exception as e:
                    errors.append(f"Immunization sync error: {str(e)}")
            
            # In a real implementation, update sync status in database
            print(f"Sync {sync_id} completed: {records_synced}/{records_processed} records synced")
            
    except Exception as e:
        print(f"Sync {sync_id} failed: {str(e)}")
        # In a real implementation, update sync status with error