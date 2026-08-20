"""
Hospital Patients API routes (Categoría 10)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Patient, UrgencyLevel
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class PatientCreate(BaseModel):
    full_name: str
    age: Optional[int] = None
    gender: Optional[str] = None
    id_document: Optional[str] = None
    hospital_name: str
    hospital_address: Optional[str] = None
    hospital_lat: Optional[float] = None
    hospital_lng: Optional[float] = None
    condition: Optional[str] = None
    severity: UrgencyLevel = UrgencyLevel.MEDIUM
    needs_evacuation: bool = False
    contact_family: Optional[str] = None
    contact_phone: Optional[str] = None
    notes: Optional[str] = None
    source_url: Optional[str] = None


class PatientUpdate(BaseModel):
    condition: Optional[str] = None
    severity: Optional[UrgencyLevel] = None
    needs_evacuation: Optional[bool] = None
    notes: Optional[str] = None


class PatientResponse(BaseModel):
    id: int
    full_name: str
    age: Optional[int]
    gender: Optional[str]
    id_document: Optional[str]
    hospital_name: str
    hospital_address: Optional[str]
    hospital_lat: Optional[float]
    hospital_lng: Optional[float]
    condition: Optional[str]
    severity: str
    needs_evacuation: bool
    contact_family: Optional[str]
    contact_phone: Optional[str]
    notes: Optional[str]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[PatientResponse])
async def list_patients(
    search: Optional[str] = Query(None),
    hospital: Optional[str] = Query(None),
    severity: Optional[UrgencyLevel] = Query(None),
    needs_evacuation: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Patient)
    if search:
        query = query.filter(or_(Patient.full_name.ilike(f"%{search}%"), Patient.id_document.ilike(f"%{search}%")))
    if hospital:
        query = query.filter(Patient.hospital_name.ilike(f"%{hospital}%"))
    if severity:
        query = query.filter(Patient.severity == severity)
    if needs_evacuation is not None:
        query = query.filter(Patient.needs_evacuation == needs_evacuation)
    return query.order_by(Patient.severity.desc(), Patient.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    data: PatientCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    patient = Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: int,
    data: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(patient, key, value)
    db.commit()
    db.refresh(patient)
    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    db.delete(patient)
    db.commit()