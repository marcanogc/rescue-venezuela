"""
Collection Centers API routes (Categoría 05)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import CollectionCenter
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class CollectionCenterCreate(BaseModel):
    name: str
    description: Optional[str] = None
    address: str
    location_lat: float
    location_lng: float
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    operating_hours: Optional[str] = None
    accepts_supplies: Optional[List[str]] = None
    current_capacity: Optional[int] = None
    max_capacity: Optional[int] = None
    source_url: Optional[str] = None
    external_id: Optional[str] = None


class CollectionCenterUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    operating_hours: Optional[str] = None
    accepts_supplies: Optional[List[str]] = None
    current_capacity: Optional[int] = None
    max_capacity: Optional[int] = None
    is_active: Optional[bool] = None


class CollectionCenterResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    address: str
    location_lat: float
    location_lng: float
    contact_name: Optional[str]
    contact_phone: Optional[str]
    operating_hours: Optional[str]
    accepts_supplies: Optional[list]
    current_capacity: Optional[int]
    max_capacity: Optional[int]
    is_active: bool
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[CollectionCenterResponse])
async def list_collection_centers(
    zone: Optional[str] = Query(None),
    active_only: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(CollectionCenter)
    if zone:
        query = query.filter(CollectionCenter.address.ilike(f"%{zone}%"))
    if active_only:
        query = query.filter(CollectionCenter.is_active == True)
    return query.offset(skip).limit(limit).all()


@router.get("/nearby", response_model=List[CollectionCenterResponse])
async def get_nearby_centers(
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(10.0),
    db: Session = Depends(get_db),
):
    """Find collection centers near a location (simple bounding box)"""
    # Approximate: 1 degree lat = 111km, 1 degree lng = 111*cos(lat) km
    lat_delta = radius_km / 111.0
    lng_delta = radius_km / (111.0 * abs(lat) if abs(lat) > 0 else 111.0)

    centers = db.query(CollectionCenter).filter(
        CollectionCenter.location_lat.between(lat - lat_delta, lat + lat_delta),
        CollectionCenter.location_lng.between(lng - lng_delta, lng + lng_delta),
        CollectionCenter.is_active == True,
    ).all()

    return centers


@router.get("/{center_id}", response_model=CollectionCenterResponse)
async def get_collection_center(center_id: int, db: Session = Depends(get_db)):
    center = db.query(CollectionCenter).filter(CollectionCenter.id == center_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="Collection center not found")
    return center


@router.post("/", response_model=CollectionCenterResponse, status_code=status.HTTP_201_CREATED)
async def create_collection_center(
    data: CollectionCenterCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    center = CollectionCenter(**data.model_dump())
    db.add(center)
    db.commit()
    db.refresh(center)
    return center


@router.put("/{center_id}", response_model=CollectionCenterResponse)
async def update_collection_center(
    center_id: int,
    data: CollectionCenterUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    center = db.query(CollectionCenter).filter(CollectionCenter.id == center_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="Collection center not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(center, key, value)
    db.commit()
    db.refresh(center)
    return center


@router.delete("/{center_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection_center(
    center_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    center = db.query(CollectionCenter).filter(CollectionCenter.id == center_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="Collection center not found")
    db.delete(center)
    db.commit()