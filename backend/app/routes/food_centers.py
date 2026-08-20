"""
Food Centers API routes (Categoría 08)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import FoodCenter
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class FoodCenterCreate(BaseModel):
    name: str
    address: str
    location_lat: float
    location_lng: float
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    meals_per_day: Optional[int] = None
    capacity: Optional[int] = None
    current_occupancy: Optional[int] = None
    operating_hours: Optional[str] = None
    needs_supplies: Optional[List[str]] = None
    source_url: Optional[str] = None


class FoodCenterUpdate(BaseModel):
    meals_per_day: Optional[int] = None
    capacity: Optional[int] = None
    current_occupancy: Optional[int] = None
    operating_hours: Optional[str] = None
    needs_supplies: Optional[List[str]] = None
    is_active: Optional[bool] = None


class FoodCenterResponse(BaseModel):
    id: int
    name: str
    address: str
    location_lat: float
    location_lng: float
    contact_name: Optional[str]
    contact_phone: Optional[str]
    meals_per_day: Optional[int]
    capacity: Optional[int]
    current_occupancy: Optional[int]
    operating_hours: Optional[str]
    needs_supplies: Optional[list]
    is_active: bool
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[FoodCenterResponse])
async def list_food_centers(
    zone: Optional[str] = Query(None),
    active_only: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(FoodCenter)
    if zone:
        query = query.filter(FoodCenter.address.ilike(f"%{zone}%"))
    if active_only:
        query = query.filter(FoodCenter.is_active == True)
    return query.offset(skip).limit(limit).all()


@router.get("/{center_id}", response_model=FoodCenterResponse)
async def get_food_center(center_id: int, db: Session = Depends(get_db)):
    center = db.query(FoodCenter).filter(FoodCenter.id == center_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="Food center not found")
    return center


@router.post("/", response_model=FoodCenterResponse, status_code=status.HTTP_201_CREATED)
async def create_food_center(
    data: FoodCenterCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    center = FoodCenter(**data.model_dump())
    db.add(center)
    db.commit()
    db.refresh(center)
    return center


@router.put("/{center_id}", response_model=FoodCenterResponse)
async def update_food_center(
    center_id: int,
    data: FoodCenterUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    center = db.query(FoodCenter).filter(FoodCenter.id == center_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="Food center not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(center, key, value)
    db.commit()
    db.refresh(center)
    return center


@router.delete("/{center_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_food_center(
    center_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    center = db.query(FoodCenter).filter(FoodCenter.id == center_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="Food center not found")
    db.delete(center)
    db.commit()