"""
Logistics API routes (Categoría 12)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Logistics
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class LogisticsCreate(BaseModel):
    transport_type: str
    driver_name: Optional[str] = None
    driver_phone: Optional[str] = None
    vehicle_plate: Optional[str] = None
    capacity_kg: Optional[float] = None
    current_location_lat: Optional[float] = None
    current_location_lng: Optional[float] = None
    origin: str
    destination: str
    destination_lat: Optional[float] = None
    destination_lng: Optional[float] = None
    supplies_on_board: Optional[dict] = None
    estimated_arrival: Optional[datetime] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None


class LogisticsUpdate(BaseModel):
    current_location_lat: Optional[float] = None
    current_location_lng: Optional[float] = None
    route_status: Optional[str] = None
    estimated_arrival: Optional[datetime] = None
    is_available: Optional[bool] = None
    notes: Optional[str] = None


class LogisticsResponse(BaseModel):
    id: int
    transport_type: str
    driver_name: Optional[str]
    driver_phone: Optional[str]
    vehicle_plate: Optional[str]
    capacity_kg: Optional[float]
    current_location_lat: Optional[float]
    current_location_lng: Optional[float]
    origin: str
    destination: str
    destination_lat: Optional[float]
    destination_lng: Optional[float]
    route_status: str
    supplies_on_board: Optional[dict]
    estimated_arrival: Optional[datetime]
    is_available: bool
    notes: Optional[str]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[LogisticsResponse])
async def list_logistics(
    transport_type: Optional[str] = Query(None),
    route_status: Optional[str] = Query(None),
    available: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Logistics)
    if transport_type:
        query = query.filter(Logistics.transport_type == transport_type)
    if route_status:
        query = query.filter(Logistics.route_status == route_status)
    if available is not None:
        query = query.filter(Logistics.is_available == available)
    return query.offset(skip).limit(limit).all()


@router.get("/{logistics_id}", response_model=LogisticsResponse)
async def get_logistics(logistics_id: int, db: Session = Depends(get_db)):
    item = db.query(Logistics).filter(Logistics.id == logistics_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Logistics record not found")
    return item


@router.post("/", response_model=LogisticsResponse, status_code=status.HTTP_201_CREATED)
async def create_logistics(
    data: LogisticsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = Logistics(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{logistics_id}", response_model=LogisticsResponse)
async def update_logistics(
    logistics_id: int,
    data: LogisticsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(Logistics).filter(Logistics.id == logistics_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Logistics record not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{logistics_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_logistics(
    logistics_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(Logistics).filter(Logistics.id == logistics_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Logistics record not found")
    db.delete(item)
    db.commit()