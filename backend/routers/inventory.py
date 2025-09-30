"""
Inventory router for stock management and alerts
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, date, timedelta
from pydantic import BaseModel

from database import get_db, StockLevel, Facility
from routers.auth import get_current_user

router = APIRouter()

class StockLevelCreate(BaseModel):
    facility_id: str
    commodity_code: str
    commodity_name: str
    current_stock: int
    minimum_stock: int
    maximum_stock: int
    unit_of_measure: Optional[str] = None
    expiry_date: Optional[date] = None
    batch_number: Optional[str] = None

class StockLevelResponse(BaseModel):
    id: int
    facility_id: str
    commodity_code: str
    commodity_name: str
    current_stock: int
    minimum_stock: int
    maximum_stock: int
    unit_of_measure: Optional[str]
    last_updated: datetime
    expiry_date: Optional[date]
    batch_number: Optional[str]

    class Config:
        from_attributes = True

class StockAlert(BaseModel):
    facility_id: str
    commodity_code: str
    commodity_name: str
    current_stock: int
    minimum_stock: int
    stock_status: str  # low_stock, out_of_stock, overstock
    days_until_expiry: Optional[int]
    severity: str

class CommoditySummary(BaseModel):
    commodity_code: str
    commodity_name: str
    total_stock: int
    facilities_with_stock: int
    facilities_low_stock: int
    facilities_out_of_stock: int
    last_updated: Optional[datetime]

@router.post("/stock-levels", response_model=StockLevelResponse)
async def create_stock_level(
    stock_level: StockLevelCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create or update a stock level record"""
    
    # Check if stock level already exists for this facility and commodity
    existing_stock = db.query(StockLevel).filter(
        StockLevel.facility_id == stock_level.facility_id,
        StockLevel.commodity_code == stock_level.commodity_code
    ).first()
    
    if existing_stock:
        # Update existing record
        existing_stock.current_stock = stock_level.current_stock
        existing_stock.minimum_stock = stock_level.minimum_stock
        existing_stock.maximum_stock = stock_level.maximum_stock
        existing_stock.unit_of_measure = stock_level.unit_of_measure
        existing_stock.expiry_date = stock_level.expiry_date
        existing_stock.batch_number = stock_level.batch_number
        existing_stock.last_updated = datetime.utcnow()
        
        db.commit()
        db.refresh(existing_stock)
        return existing_stock
    else:
        # Create new record
        db_stock = StockLevel(**stock_level.dict())
        db.add(db_stock)
        db.commit()
        db.refresh(db_stock)
        return db_stock

@router.get("/stock-levels", response_model=List[StockLevelResponse])
async def get_stock_levels(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    facility_id: Optional[str] = None,
    commodity_code: Optional[str] = None,
    low_stock_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get stock levels with filtering options"""
    
    query = db.query(StockLevel)
    
    if facility_id:
        query = query.filter(StockLevel.facility_id == facility_id)
    if commodity_code:
        query = query.filter(StockLevel.commodity_code == commodity_code)
    if low_stock_only:
        query = query.filter(StockLevel.current_stock <= StockLevel.minimum_stock)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.join(Facility, StockLevel.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    stock_levels = query.order_by(desc(StockLevel.last_updated)).offset(skip).limit(limit).all()
    return stock_levels

@router.get("/stock-levels/{facility_id}/{commodity_code}", response_model=StockLevelResponse)
async def get_stock_level(
    facility_id: str,
    commodity_code: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific stock level"""
    
    stock_level = db.query(StockLevel).filter(
        StockLevel.facility_id == facility_id,
        StockLevel.commodity_code == commodity_code
    ).first()
    
    if not stock_level:
        raise HTTPException(status_code=404, detail="Stock level not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and current_user.get("district"):
        facility = db.query(Facility).filter(Facility.facility_id == facility_id).first()
        if not facility or facility.district != current_user["district"]:
            raise HTTPException(status_code=403, detail="Access denied")
    
    return stock_level

@router.get("/stock-alerts", response_model=List[StockAlert])
async def get_stock_alerts(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get stock alerts for low stock, out of stock, and expiring items"""
    
    query = db.query(StockLevel)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.join(Facility, StockLevel.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    stock_levels = query.all()
    alerts = []
    
    for stock in stock_levels:
        # Check for low stock or out of stock
        stock_status = None
        severity = None
        days_until_expiry = None
        
        if stock.current_stock == 0:
            stock_status = "out_of_stock"
            severity = "critical"
        elif stock.current_stock <= stock.minimum_stock:
            stock_status = "low_stock"
            severity = "high" if stock.current_stock < stock.minimum_stock * 0.5 else "medium"
        elif stock.current_stock > stock.maximum_stock:
            stock_status = "overstock"
            severity = "low"
        
        # Check for expiring items
        if stock.expiry_date:
            days_until_expiry = (stock.expiry_date - date.today()).days
            if days_until_expiry <= 30 and days_until_expiry >= 0:
                if severity != "critical":
                    severity = "medium"
                stock_status = stock_status or "expiring_soon"
        
        if stock_status:
            alerts.append(StockAlert(
                facility_id=stock.facility_id,
                commodity_code=stock.commodity_code,
                commodity_name=stock.commodity_name,
                current_stock=stock.current_stock,
                minimum_stock=stock.minimum_stock,
                stock_status=stock_status,
                days_until_expiry=days_until_expiry,
                severity=severity
            ))
    
    return alerts

@router.get("/commodity-summary", response_model=List[CommoditySummary])
async def get_commodity_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get summary of all commodities across facilities"""
    
    query = db.query(StockLevel)
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.join(Facility, StockLevel.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    stock_levels = query.all()
    
    # Group by commodity
    commodity_data = {}
    for stock in stock_levels:
        if stock.commodity_code not in commodity_data:
            commodity_data[stock.commodity_code] = {
                "commodity_name": stock.commodity_name,
                "total_stock": 0,
                "facilities_with_stock": 0,
                "facilities_low_stock": 0,
                "facilities_out_of_stock": 0,
                "last_updated": None
            }
        
        data = commodity_data[stock.commodity_code]
        data["total_stock"] += stock.current_stock
        data["facilities_with_stock"] += 1
        
        if stock.current_stock == 0:
            data["facilities_out_of_stock"] += 1
        elif stock.current_stock <= stock.minimum_stock:
            data["facilities_low_stock"] += 1
        
        if not data["last_updated"] or stock.last_updated > data["last_updated"]:
            data["last_updated"] = stock.last_updated
    
    return [
        CommoditySummary(
            commodity_code=code,
            commodity_name=data["commodity_name"],
            total_stock=data["total_stock"],
            facilities_with_stock=data["facilities_with_stock"],
            facilities_low_stock=data["facilities_low_stock"],
            facilities_out_of_stock=data["facilities_out_of_stock"],
            last_updated=data["last_updated"]
        )
        for code, data in commodity_data.items()
    ]

@router.get("/expiring-items")
async def get_expiring_items(
    days_ahead: int = Query(30, ge=1, le=180),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get items expiring in the next N days"""
    
    expiry_date = date.today() + timedelta(days=days_ahead)
    
    query = db.query(StockLevel).filter(
        StockLevel.expiry_date <= expiry_date,
        StockLevel.expiry_date >= date.today(),
        StockLevel.current_stock > 0
    )
    
    # Apply user district filter if not admin
    if current_user.get("role") != "admin" and current_user.get("district"):
        query = query.join(Facility, StockLevel.facility_id == Facility.facility_id)
        query = query.filter(Facility.district == current_user["district"])
    
    expiring_items = query.order_by(StockLevel.expiry_date).all()
    
    return [
        {
            "facility_id": item.facility_id,
            "commodity_code": item.commodity_code,
            "commodity_name": item.commodity_name,
            "current_stock": item.current_stock,
            "batch_number": item.batch_number,
            "expiry_date": item.expiry_date,
            "days_until_expiry": (item.expiry_date - date.today()).days,
            "unit_of_measure": item.unit_of_measure
        }
        for item in expiring_items
    ]

@router.post("/stock-levels/{facility_id}/{commodity_code}/adjust")
async def adjust_stock_level(
    facility_id: str,
    commodity_code: str,
    adjustment: int,
    reason: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Adjust stock level (add or subtract)"""
    
    stock_level = db.query(StockLevel).filter(
        StockLevel.facility_id == facility_id,
        StockLevel.commodity_code == commodity_code
    ).first()
    
    if not stock_level:
        raise HTTPException(status_code=404, detail="Stock level not found")
    
    # Check user permissions
    if current_user.get("role") != "admin" and current_user.get("district"):
        facility = db.query(Facility).filter(Facility.facility_id == facility_id).first()
        if not facility or facility.district != current_user["district"]:
            raise HTTPException(status_code=403, detail="Access denied")
    
    # Adjust stock
    new_stock = stock_level.current_stock + adjustment
    if new_stock < 0:
        raise HTTPException(status_code=400, detail="Stock adjustment would result in negative stock")
    
    stock_level.current_stock = new_stock
    stock_level.last_updated = datetime.utcnow()
    
    db.commit()
    
    return {
        "message": "Stock level adjusted successfully",
        "facility_id": facility_id,
        "commodity_code": commodity_code,
        "previous_stock": stock_level.current_stock - adjustment,
        "new_stock": stock_level.current_stock,
        "adjustment": adjustment,
        "reason": reason,
        "adjusted_by": current_user["username"],
        "adjusted_at": stock_level.last_updated
    }