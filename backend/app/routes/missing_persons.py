"""
Missing Persons API routes (Categoría 01)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import MissingPerson, PersonStatus
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class MissingPersonCreate(BaseModel):
    full_name: str
    age: Optional[int] = None
    gender: Optional[str] = None
    id_document: Optional[str] = None
    description: Optional[str] = None
    last_seen_location: Optional[str] = None
    last_seen_date: Optional[datetime] = None
    last_seen_lat: Optional[float] = None
    last_seen_lng: Optional[float] = None
    photo_url: Optional[str] = None
    reporter_name: Optional[str] = None
    reporter_phone: Optional[str] = None
    reporter_telegram: Optional[str] = None
    source_url: Optional[str] = None
    external_id: Optional[str] = None
    notes: Optional[str] = None


class MissingPersonUpdate(BaseModel):
    full_name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    id_document: Optional[str] = None
    description: Optional[str] = None
    last_seen_location: Optional[str] = None
    last_seen_date: Optional[datetime] = None
    last_seen_lat: Optional[float] = None
    last_seen_lng: Optional[float] = None
    status: Optional[PersonStatus] = None
    photo_url: Optional[str] = None
    notes: Optional[str] = None


class MissingPersonResponse(BaseModel):
    id: int
    full_name: str
    age: Optional[int]
    gender: Optional[str]
    id_document: Optional[str]
    description: Optional[str]
    last_seen_location: Optional[str]
    last_seen_date: Optional[datetime]
    last_seen_lat: Optional[float]
    last_seen_lng: Optional[float]
    status: str
    photo_url: Optional[str]
    reporter_name: Optional[str]
    reporter_phone: Optional[str]
    reporter_telegram: Optional[str]
    source_url: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


@router.get("/", response_model=List[MissingPersonResponse])
async def list_missing_persons(
    search: Optional[str] = Query(None, description="Search by name or ID"),
    status_filter: Optional[PersonStatus] = Query(None, alias="status"),
    zone: Optional[str] = Query(None, description="Filter by zone"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """List missing persons with optional filters"""
    query = db.query(MissingPerson)

    if search:
        query = query.filter(
            or_(
                MissingPerson.full_name.ilike(f"%{search}%"),
                MissingPerson.id_document.ilike(f"%{search}%"),
            )
        )

    if status_filter:
        query = query.filter(MissingPerson.status == status_filter)

    if zone:
        query = query.filter(MissingPerson.last_seen_location.ilike(f"%{zone}%"))

    query = query.order_by(MissingPerson.created_at.desc())
    return query.offset(skip).limit(limit).all()


@router.get("/{person_id}", response_model=MissingPersonResponse)
async def get_missing_person(person_id: int, db: Session = Depends(get_db)):
    """Get a specific missing person by ID"""
    person = db.query(MissingPerson).filter(MissingPerson.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Missing person not found")
    return person


@router.post("/", response_model=MissingPersonResponse, status_code=status.HTTP_201_CREATED)
async def create_missing_person(
    data: MissingPersonCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """Register a new missing person"""
    person = MissingPerson(**data.model_dump())
    db.add(person)
    db.commit()
    db.refresh(person)
    return person


@router.put("/{person_id}", response_model=MissingPersonResponse)
async def update_missing_person(
    person_id: int,
    data: MissingPersonUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a missing person record"""
    person = db.query(MissingPerson).filter(MissingPerson.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Missing person not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(person, key, value)

    db.commit()
    db.refresh(person)
    return person


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_missing_person(
    person_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a missing person record"""
    person = db.query(MissingPerson).filter(MissingPerson.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Missing person not found")

    db.delete(person)
    db.commit()