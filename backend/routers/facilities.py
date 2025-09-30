"""
Facilities router for facility management and metadata
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from database import get_db, Facility
from routers.auth import get_current_user

router = APIRouter()

class FacilityCreate(BaseModel):
    facility_id: str
    facility_name: str
    facility_type: str
    district: str
    region: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None

class FacilityResponse(BaseModel):
    id: int
    facility_id: str
    facility_name: str
    facility_type: str
    district: str
    region: str
    latitude: Optional[float]
    longitude: Optional[float]
    location: Optional[dict]
    contact_person: Optional[str]
    contact_phone: Optional[str]
    contact_email: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class FacilitySummary(BaseModel):
    district: str
    total_facilities: int
    facility_types: dict
    active_facilities: int

@router.post("/facilities", response_model=FacilityResponse)
async def create_facility(
    facility: FacilityCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create a new facility"""
    
    # Check if facility already exists
    existing_facility = db.query(Facility).filter(Facility.facility_id == facility.facility_id).first()
    if existing_facility:
        raise HTTPException(status_code=400, detail="Facility already exists")
    
    # Create location geometry if coordinates provided
    location = None
    if facility.latitude is not None and facility.longitude is not None:
        from geoalchemy2.functions import ST_SetSRID, ST_MakePoint
        location = ST_SetSRID(ST_MakePoint(facility.longitude, facility.latitude), 4326)
    
    # Create new facility
    db_facility = Facility(
        facility_id=facility.facility_id,
        facility_name=facility.facility_name,
        facility_type=facility.facility_type,
        district=facility.district,
        region=facility.region,
        latitude=facility.latitude,
        longitude=facility.longitude,
        location=location,
        contact_person=facility.contact_person,
        contact_phone=facility.contact_phone,
        contact_email=facility.contact_email
    )
    
    db.add(db_facility)
    db.commit()
    db.refresh(db_facility)
    
    return db_facility

@router.get("/facilities", response_model=List[FacilityResponse])
async def get_facilities(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    district: Optional[str] = None,
    region: Optional[str] = None,
    facility_type: Optional[str] = None,
    active_only: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get facilities with filtering options"""
    
    query = db.query(Facility)
    
    if district:
        query = query.filter(Facility.district == district)
    if region:
        query = query.filter(Facility.region == region)
    if facility_type:
        query = query.filter(Facility.facility_type == facility_type)
    if active_only:
        query = query.filter(Facility.is_active == True)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Facility.district == current_user["district"])
    
    facilities = query.order_by(Facility.facility_name).offset(skip).limit(limit).all()
    
    # Convert geometry to dict for response
    facility_responses = []
    for facility in facilities:
        facility_dict = {
            "id": facility.id,
            "facility_id": facility.facility_id,
            "facility_name": facility.facility_name,
            "facility_type": facility.facility_type,
            "district": facility.district,
            "region": facility.region,
            "latitude": float(facility.latitude) if facility.latitude else None,
            "longitude": float(facility.longitude) if facility.longitude else None,
            "location": None,
            "contact_person": facility.contact_person,
            "contact_phone": facility.contact_phone,
            "contact_email": facility.contact_email,
            "is_active": facility.is_active,
            "created_at": facility.created_at,
            "updated_at": facility.updated_at
        }
        
        # Convert geometry to coordinates if available
        if facility.location:
            from geoalchemy2.functions import ST_AsGeoJSON
            location_result = db.execute(ST_AsGeoJSON(facility.location)).scalar()
            if location_result:
                import json
                location_data = json.loads(location_result)
                if location_data.get("type") == "Point" and location_data.get("coordinates"):
                    facility_dict["location"] = {
                        "type": "Point",
                        "coordinates": location_data["coordinates"]
                    }
        
        facility_responses.append(facility_dict)
    
    return facility_responses

@router.get("/facilities/{facility_id}", response_model=FacilityResponse)
async def get_facility(
    facility_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific facility"""
    
    facility = db.query(Facility).filter(Facility.facility_id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and facility.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Convert geometry to coordinates if available
    location = None
    if facility.location:
        from geoalchemy2.functions import ST_AsGeoJSON
        location_result = db.execute(ST_AsGeoJSON(facility.location)).scalar()
        if location_result:
            import json
            location_data = json.loads(location_result)
            if location_data.get("type") == "Point" and location_data.get("coordinates"):
                location = {
                    "type": "Point",
                    "coordinates": location_data["coordinates"]
                }
    
    return {
        "id": facility.id,
        "facility_id": facility.facility_id,
        "facility_name": facility.facility_name,
        "facility_type": facility.facility_type,
        "district": facility.district,
        "region": facility.region,
        "latitude": float(facility.latitude) if facility.latitude else None,
        "longitude": float(facility.longitude) if facility.longitude else None,
        "location": location,
        "contact_person": facility.contact_person,
        "contact_phone": facility.contact_phone,
        "contact_email": facility.contact_email,
        "is_active": facility.is_active,
        "created_at": facility.created_at,
        "updated_at": facility.updated_at
    }

@router.put("/facilities/{facility_id}", response_model=FacilityResponse)
async def update_facility(
    facility_id: str,
    facility_update: FacilityCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Update a facility"""
    
    facility = db.query(Facility).filter(Facility.facility_id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and facility.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Update facility fields
    facility.facility_name = facility_update.facility_name
    facility.facility_type = facility_update.facility_type
    facility.district = facility_update.district
    facility.region = facility_update.region
    facility.latitude = facility_update.latitude
    facility.longitude = facility_update.longitude
    facility.contact_person = facility_update.contact_person
    facility.contact_phone = facility_update.contact_phone
    facility.contact_email = facility_update.contact_email
    facility.updated_at = datetime.utcnow()
    
    # Update location geometry if coordinates provided
    if facility_update.latitude is not None and facility_update.longitude is not None:
        from geoalchemy2.functions import ST_SetSRID, ST_MakePoint
        facility.location = ST_SetSRID(ST_MakePoint(facility_update.longitude, facility_update.latitude), 4326)
    
    db.commit()
    db.refresh(facility)
    
    return facility

@router.delete("/facilities/{facility_id}")
async def deactivate_facility(
    facility_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Deactivate a facility (soft delete)"""
    
    facility = db.query(Facility).filter(Facility.facility_id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and facility.district != current_user.get("district"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    facility.is_active = False
    facility.updated_at = datetime.utcnow()
    
    db.commit()
    
    return {"message": "Facility deactivated successfully"}

@router.get("/facility-summary", response_model=List[FacilitySummary])
async def get_facility_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get facility summary by district"""
    
    query = db.query(Facility)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Facility.district == current_user["district"])
    
    facilities = query.all()
    
    # Group by district
    district_data = {}
    for facility in facilities:
        if facility.district not in district_data:
            district_data[facility.district] = {
                "total_facilities": 0,
                "facility_types": {},
                "active_facilities": 0
            }
        
        data = district_data[facility.district]
        data["total_facilities"] += 1
        
        if facility.is_active:
            data["active_facilities"] += 1
        
        facility_type = facility.facility_type
        if facility_type not in data["facility_types"]:
            data["facility_types"][facility_type] = 0
        data["facility_types"][facility_type] += 1
    
    return [
        FacilitySummary(
            district=district,
            total_facilities=data["total_facilities"],
            facility_types=data["facility_types"],
            active_facilities=data["active_facilities"]
        )
        for district, data in district_data.items()
    ]

@router.get("/facilities/search")
async def search_facilities(
    q: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Search facilities by name or ID"""
    
    query = db.query(Facility).filter(
        func.lower(Facility.facility_name).contains(q.lower()) |
        func.lower(Facility.facility_id).contains(q.lower())
    )
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.filter(Facility.district == current_user["district"])
    
    facilities = query.filter(Facility.is_active == True).limit(20).all()
    
    return [
        {
            "facility_id": facility.facility_id,
            "facility_name": facility.facility_name,
            "facility_type": facility.facility_type,
            "district": facility.district,
            "region": facility.region
        }
        for facility in facilities
    ]