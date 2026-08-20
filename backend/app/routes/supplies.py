"""
Supplies API routes (Categoría 06)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Supply, SupplyType, UrgencyLevel
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class SupplyCreate(BaseModel):
    supply_type: SupplyType
    name: str
    description: Optional[str] = None
    quantity: int
    unit: str
    urgency: UrgencyLevel = UrgencyLevel.MEDIUM
    location_zone: str
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    collection_center_id: Optional[int] = None
    needs_transport: bool = False
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    source_url: Optional[str] = None
    external_id: Optional[str] = None


class SupplyUpdate(BaseModel):
    quantity: Optional[int] = None
    urgency: Optional[UrgencyLevel] = None
    needs_transport: Optional[bool] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None


class SupplyResponse(BaseModel):
    id: int
    supply_type: str
    name: str
    description: Optional[str]
    quantity: int
    unit: str
    urgency: str
    location_zone: str
    location_lat: Optional[float]
    location_lng: Optional[float]
    collection_center_id: Optional[int]
    needs_transport: bool
    contact_name: Optional[str]
    contact_phone: Optional[str]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[SupplyResponse])
async def list_supplies(
    supply_type: Optional[SupplyType] = Query(None),
    zone: Optional[str] = Query(None),
    urgency: Optional[UrgencyLevel] = Query(None),
    needs_transport: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Supply)
    if supply_type:
        query = query.filter(Supply.supply_type == supply_type)
    if zone:
        query = query.filter(Supply.location_zone.ilike(f"%{zone}%"))
    if urgency:
        query = query.filter(Supply.urgency == urgency)
    if needs_transport is not None:
        query = query.filter(Supply.needs_transport == needs_transport)
    query = query.order_by(Supply.urgency.desc(), Supply.created_at.desc())
    return query.offset(skip).limit(limit).all()


@router.get("/by-zone", response_model=dict)
async def get_supplies_by_zone(db: Session = Depends(get_db)):
    """Aggregate supplies grouped by zone"""
    from sqlalchemy import func
    results = db.query(
        Supply.location_zone,
        Supply.supply_type,
        func.sum(Supply.quantity).label('total_quantity'),
        func.count(Supply.id).label('report_count'),
    ).group_by(
        Supply.location_zone,
        Supply.supply_type,
    ).all()

    zones = {}
    for r in results:
        if r.location_zone not in zones:
            zones[r.location_zone] = {}
        zones[r.location_zone][r.supply_type.value] = {
            'total_quantity': r.total_quantity,
            'report_count': r.report_count,
        }
    return zones


@router.get("/{supply_id}", response_model=SupplyResponse)
async def get_supply(supply_id: int, db: Session = Depends(get_db)):
    supply = db.query(Supply).filter(Supply.id == supply_id).first()
    if not supply:
        raise HTTPException(status_code=404, detail="Supply not found")
    return supply


@router.post("/", response_model=SupplyResponse, status_code=status.HTTP_201_CREATED)
async def create_supply(
    data: SupplyCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    supply = Supply(**data.model_dump())
    db.add(supply)
    db.commit()
    db.refresh(supply)
    return supply


@router.put("/{supply_id}", response_model=SupplyResponse)
async def update_supply(
    supply_id: int,
    data: SupplyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    supply = db.query(Supply).filter(Supply.id == supply_id).first()
    if not supply:
        raise HTTPException(status_code=404, detail="Supply not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(supply, key, value)
    db.commit()
    db.refresh(supply)
    return supply


@router.delete("/{supply_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supply(
    supply_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    supply = db.query(Supply).filter(Supply.id == supply_id).first()
    if not supply:
        raise HTTPException(status_code=404, detail="Supply not found")
    db.delete(supply)
    db.commit()