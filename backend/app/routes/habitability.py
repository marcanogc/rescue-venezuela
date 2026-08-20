"""
Habitability Inspections API routes (Categoría 04)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import HabitabilityInspection, InspectionStatus
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class HabitabilityCreate(BaseModel):
    inspector_name: Optional[str] = None
    property_address: str
    location_lat: float
    location_lng: float
    structural_damage: Optional[str] = None
    electrical_damage: Optional[str] = None
    water_damage: Optional[str] = None
    gas_leak: bool = False
    is_habitable: bool = True
    recommendations: Optional[str] = None
    photos: Optional[List[str]] = None
    source_url: Optional[str] = None


class HabitabilityUpdate(BaseModel):
    status: Optional[InspectionStatus] = None
    structural_damage: Optional[str] = None
    electrical_damage: Optional[str] = None
    water_damage: Optional[str] = None
    gas_leak: Optional[bool] = None
    is_habitable: Optional[bool] = None
    recommendations: Optional[str] = None


class HabitabilityResponse(BaseModel):
    id: int
    inspector_name: Optional[str]
    property_address: str
    location_lat: float
    location_lng: float
    status: str
    structural_damage: Optional[str]
    electrical_damage: Optional[str]
    water_damage: Optional[str]
    gas_leak: bool
    is_habitable: bool
    recommendations: Optional[str]
    photos: Optional[list]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


router = APIRouter()


@router.get("/", response_model=List[HabitabilityResponse])
async def list_inspections(
    status_filter: Optional[InspectionStatus] = Query(None, alias="status"),
    zone: Optional[str] = Query(None),
    habitable: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(HabitabilityInspection)
    if status_filter:
        query = query.filter(HabitabilityInspection.status == status_filter)
    if zone:
        query = query.filter(HabitabilityInspection.property_address.ilike(f"%{zone}%"))
    if habitable is not None:
        query = query.filter(HabitabilityInspection.is_habitable == habitable)
    return query.offset(skip).limit(limit).all()


@router.get("/{inspection_id}", response_model=HabitabilityResponse)
async def get_inspection(inspection_id: int, db: Session = Depends(get_db)):
    inspection = db.query(HabitabilityInspection).filter(HabitabilityInspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return inspection


@router.post("/", response_model=HabitabilityResponse, status_code=status.HTTP_201_CREATED)
async def create_inspection(
    data: HabitabilityCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    inspection = HabitabilityInspection(**data.model_dump())
    if current_user:
        inspection.inspector_id = current_user.id
    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    return inspection


@router.put("/{inspection_id}", response_model=HabitabilityResponse)
async def update_inspection(
    inspection_id: int,
    data: HabitabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inspection = db.query(HabitabilityInspection).filter(HabitabilityInspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(inspection, key, value)
    db.commit()
    db.refresh(inspection)
    return inspection


@router.delete("/{inspection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inspection(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inspection = db.query(HabitabilityInspection).filter(HabitabilityInspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    db.delete(inspection)
    db.commit()