"""
Medical & Psychological Support API routes (Categoría 13)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import MedicalSupport
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class MedicalSupportCreate(BaseModel):
    support_type: str
    provider_name: str
    provider_type: str
    specialty: Optional[str] = None
    phone: str
    address: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    is_mobile: bool = False
    availability: Optional[str] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None


class MedicalSupportUpdate(BaseModel):
    is_available: Optional[bool] = None
    availability: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    notes: Optional[str] = None


class MedicalSupportResponse(BaseModel):
    id: int
    support_type: str
    provider_name: str
    provider_type: str
    specialty: Optional[str]
    phone: str
    address: Optional[str]
    location_lat: Optional[float]
    location_lng: Optional[float]
    is_mobile: bool
    availability: Optional[str]
    is_available: bool
    notes: Optional[str]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[MedicalSupportResponse])
async def list_medical_support(
    support_type: Optional[str] = Query(None),
    provider_type: Optional[str] = Query(None),
    available: Optional[bool] = Query(None),
    mobile: Optional[bool] = Query(None),
    zone: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(MedicalSupport)
    if support_type:
        query = query.filter(MedicalSupport.support_type == support_type)
    if provider_type:
        query = query.filter(MedicalSupport.provider_type.ilike(f"%{provider_type}%"))
    if available is not None:
        query = query.filter(MedicalSupport.is_available == available)
    if mobile is not None:
        query = query.filter(MedicalSupport.is_mobile == mobile)
    if zone:
        query = query.filter(MedicalSupport.address.ilike(f"%{zone}%"))
    return query.offset(skip).limit(limit).all()


@router.get("/{support_id}", response_model=MedicalSupportResponse)
async def get_medical_support(support_id: int, db: Session = Depends(get_db)):
    item = db.query(MedicalSupport).filter(MedicalSupport.id == support_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Medical support not found")
    return item


@router.post("/", response_model=MedicalSupportResponse, status_code=status.HTTP_201_CREATED)
async def create_medical_support(
    data: MedicalSupportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = MedicalSupport(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{support_id}", response_model=MedicalSupportResponse)
async def update_medical_support(
    support_id: int,
    data: MedicalSupportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(MedicalSupport).filter(MedicalSupport.id == support_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Medical support not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{support_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_medical_support(
    support_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(MedicalSupport).filter(MedicalSupport.id == support_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Medical support not found")
    db.delete(item)
    db.commit()