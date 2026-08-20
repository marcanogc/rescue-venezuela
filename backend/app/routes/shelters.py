"""
Shelters API routes (Categoría 09)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Shelter
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class ShelterCreate(BaseModel):
    name: str
    address: str
    location_lat: float
    location_lng: float
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    capacity: int
    current_occupancy: int = 0
    accepts_pets: bool = False
    has_medical: bool = False
    has_food: bool = False
    has_water: bool = False
    has_electricity: bool = False
    operating_hours: Optional[str] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None


class ShelterUpdate(BaseModel):
    current_occupancy: Optional[int] = None
    accepts_pets: Optional[bool] = None
    has_medical: Optional[bool] = None
    has_food: Optional[bool] = None
    has_water: Optional[bool] = None
    has_electricity: Optional[bool] = None
    operating_hours: Optional[str] = None
    notes: Optional[str] = None


class ShelterResponse(BaseModel):
    id: int
    name: str
    address: str
    location_lat: float
    location_lng: float
    contact_name: Optional[str]
    contact_phone: Optional[str]
    capacity: int
    current_occupancy: int
    accepts_pets: bool
    has_medical: bool
    has_food: bool
    has_water: bool
    has_electricity: bool
    operating_hours: Optional[str]
    notes: Optional[str]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[ShelterResponse])
async def list_shelters(
    zone: Optional[str] = Query(None),
    has_availability: Optional[bool] = Query(None),
    accepts_pets: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Shelter)
    if zone:
        query = query.filter(Shelter.address.ilike(f"%{zone}%"))
    if has_availability:
        query = query.filter(Shelter.current_occupancy < Shelter.capacity)
    if accepts_pets is not None:
        query = query.filter(Shelter.accepts_pets == accepts_pets)
    return query.offset(skip).limit(limit).all()


@router.get("/{shelter_id}", response_model=ShelterResponse)
async def get_shelter(shelter_id: int, db: Session = Depends(get_db)):
    shelter = db.query(Shelter).filter(Shelter.id == shelter_id).first()
    if not shelter:
        raise HTTPException(status_code=404, detail="Shelter not found")
    return shelter


@router.post("/", response_model=ShelterResponse, status_code=status.HTTP_201_CREATED)
async def create_shelter(
    data: ShelterCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shelter = Shelter(**data.model_dump())
    db.add(shelter)
    db.commit()
    db.refresh(shelter)
    return shelter


@router.put("/{shelter_id}", response_model=ShelterResponse)
async def update_shelter(
    shelter_id: int,
    data: ShelterUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shelter = db.query(Shelter).filter(Shelter.id == shelter_id).first()
    if not shelter:
        raise HTTPException(status_code=404, detail="Shelter not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(shelter, key, value)
    db.commit()
    db.refresh(shelter)
    return shelter


@router.delete("/{shelter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_shelter(
    shelter_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shelter = db.query(Shelter).filter(Shelter.id == shelter_id).first()
    if not shelter:
        raise HTTPException(status_code=404, detail="Shelter not found")
    db.delete(shelter)
    db.commit()