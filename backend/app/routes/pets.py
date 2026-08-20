"""
Pets API routes (Categoría 11)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Pet
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class PetCreate(BaseModel):
    pet_type: str
    name: Optional[str] = None
    breed: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None
    status: str = "lost"
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    last_seen_location: Optional[str] = None
    photo_url: Optional[str] = None
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    rescuer_name: Optional[str] = None
    rescuer_phone: Optional[str] = None
    shelter_id: Optional[int] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None


class PetUpdate(BaseModel):
    status: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    rescuer_name: Optional[str] = None
    rescuer_phone: Optional[str] = None
    shelter_id: Optional[int] = None
    notes: Optional[str] = None


class PetResponse(BaseModel):
    id: int
    pet_type: str
    name: Optional[str]
    breed: Optional[str]
    color: Optional[str]
    description: Optional[str]
    status: str
    location_lat: Optional[float]
    location_lng: Optional[float]
    last_seen_location: Optional[str]
    photo_url: Optional[str]
    owner_name: Optional[str]
    owner_phone: Optional[str]
    rescuer_name: Optional[str]
    rescuer_phone: Optional[str]
    shelter_id: Optional[int]
    notes: Optional[str]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[PetResponse])
async def list_pets(
    status_filter: Optional[str] = Query(None, alias="status"),
    pet_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Pet)
    if status_filter:
        query = query.filter(Pet.status == status_filter)
    if pet_type:
        query = query.filter(Pet.pet_type == pet_type)
    if search:
        query = query.filter(or_(Pet.name.ilike(f"%{search}%"), Pet.owner_name.ilike(f"%{search}%")))
    return query.order_by(Pet.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{pet_id}", response_model=PetResponse)
async def get_pet(pet_id: int, db: Session = Depends(get_db)):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    return pet


@router.post("/", response_model=PetResponse, status_code=status.HTTP_201_CREATED)
async def create_pet(
    data: PetCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    pet = Pet(**data.model_dump())
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


@router.put("/{pet_id}", response_model=PetResponse)
async def update_pet(
    pet_id: int,
    data: PetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(pet, key, value)
    db.commit()
    db.refresh(pet)
    return pet


@router.delete("/{pet_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pet(
    pet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    db.delete(pet)
    db.commit()