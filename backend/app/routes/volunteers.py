"""
Volunteers API routes (Categoría 03)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Volunteer
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class VolunteerCreate(BaseModel):
    full_name: str
    phone: str
    telegram_username: Optional[str] = None
    skills: Optional[List[str]] = None
    availability: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    assigned_zone: Optional[str] = None
    notes: Optional[str] = None


class VolunteerUpdate(BaseModel):
    skills: Optional[List[str]] = None
    availability: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    assigned_zone: Optional[str] = None
    is_available: Optional[bool] = None
    notes: Optional[str] = None


class VolunteerResponse(BaseModel):
    id: int
    full_name: str
    phone: str
    telegram_username: Optional[str]
    skills: Optional[list]
    availability: Optional[str]
    location_lat: Optional[float]
    location_lng: Optional[float]
    assigned_zone: Optional[str]
    is_active: bool
    is_available: bool
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[VolunteerResponse])
async def list_volunteers(
    zone: Optional[str] = Query(None),
    available: Optional[bool] = Query(None),
    skill: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Volunteer)
    if zone:
        query = query.filter(Volunteer.assigned_zone.ilike(f"%{zone}%"))
    if available is not None:
        query = query.filter(Volunteer.is_available == available)
    if skill:
        query = query.filter(Volunteer.skills.any(skill))
    return query.offset(skip).limit(limit).all()


@router.get("/{volunteer_id}", response_model=VolunteerResponse)
async def get_volunteer(volunteer_id: int, db: Session = Depends(get_db)):
    volunteer = db.query(Volunteer).filter(Volunteer.id == volunteer_id).first()
    if not volunteer:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    return volunteer


@router.post("/", response_model=VolunteerResponse, status_code=status.HTTP_201_CREATED)
async def create_volunteer(
    data: VolunteerCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    volunteer = Volunteer(**data.model_dump())
    if current_user:
        volunteer.user_id = current_user.id
    db.add(volunteer)
    db.commit()
    db.refresh(volunteer)
    return volunteer


@router.put("/{volunteer_id}", response_model=VolunteerResponse)
async def update_volunteer(
    volunteer_id: int,
    data: VolunteerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    volunteer = db.query(Volunteer).filter(Volunteer.id == volunteer_id).first()
    if not volunteer:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(volunteer, key, value)
    db.commit()
    db.refresh(volunteer)
    return volunteer


@router.delete("/{volunteer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_volunteer(
    volunteer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    volunteer = db.query(Volunteer).filter(Volunteer.id == volunteer_id).first()
    if not volunteer:
        raise HTTPException(status_code=404, detail="Volunteer not found")
    db.delete(volunteer)
    db.commit()