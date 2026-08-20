"""
Damage Reports API routes (Categoría 02)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import DamageReport, DamageSeverity, User
from app.utils.auth import get_current_user
from app.utils.permissions import can_edit_record, can_delete_record, filter_own_records

router = APIRouter()


class DamageReportCreate(BaseModel):
    reporter_name: Optional[str] = None
    reporter_phone: Optional[str] = None
    location_address: str
    location_lat: float
    location_lng: float
    severity: DamageSeverity = DamageSeverity.MODERATE
    description: str
    building_type: Optional[str] = None
    floors: Optional[int] = None
    people_affected: Optional[int] = None
    casualties: Optional[int] = None
    needs_evacuation: bool = False
    photos: Optional[List[str]] = None
    source_url: Optional[str] = None
    external_id: Optional[str] = None


class DamageReportUpdate(BaseModel):
    severity: Optional[DamageSeverity] = None
    description: Optional[str] = None
    people_affected: Optional[int] = None
    casualties: Optional[int] = None
    needs_evacuation: Optional[bool] = None
    is_verified: Optional[bool] = None


class DamageReportResponse(BaseModel):
    id: int
    reporter_name: Optional[str]
    reporter_phone: Optional[str]
    location_address: str
    location_lat: float
    location_lng: float
    severity: str
    description: str
    building_type: Optional[str]
    floors: Optional[int]
    people_affected: Optional[int]
    casualties: Optional[int]
    needs_evacuation: bool
    photos: Optional[list]
    source_url: Optional[str]
    is_verified: bool
    created_by: Optional[int]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


@router.get("/", response_model=List[DamageReportResponse])
async def list_damage_reports(
    severity: Optional[DamageSeverity] = Query(None),
    zone: Optional[str] = Query(None),
    verified: Optional[bool] = Query(None),
    my_only: Optional[bool] = Query(None, description="Show only my reports"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    query = db.query(DamageReport)

    # Filter by ownership if user is not admin/editor
    if current_user:
        if my_only:
            query = query.filter(DamageReport.created_by == current_user.id)
        else:
            query = filter_own_records(query, DamageReport, current_user, db)
    else:
        # Public users only see verified reports
        query = query.filter(DamageReport.is_verified == True)

    if severity:
        query = query.filter(DamageReport.severity == severity)
    if zone:
        query = query.filter(DamageReport.location_address.ilike(f"%{zone}%"))
    if verified is not None:
        query = query.filter(DamageReport.is_verified == verified)
    query = query.order_by(DamageReport.created_at.desc())
    return query.offset(skip).limit(limit).all()


@router.get("/{report_id}", response_model=DamageReportResponse)
async def get_damage_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    report = db.query(DamageReport).filter(DamageReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte de daño no encontrado")

    # Check view permission
    if current_user:
        from app.utils.permissions import can_view_record
        if not can_view_record(report, current_user):
            raise HTTPException(status_code=403, detail="No tienes permiso para ver este reporte")
    else:
        # Public users can only see verified reports
        if not report.is_verified:
            raise HTTPException(status_code=404, detail="Reporte no encontrado")

    return report


@router.post("/", response_model=DamageReportResponse, status_code=status.HTTP_201_CREATED)
async def create_damage_report(
    data: DamageReportCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    report = DamageReport(**data.model_dump())
    if current_user:
        report.reporter_id = current_user.id
        report.created_by = current_user.id
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.put("/{report_id}", response_model=DamageReportResponse)
async def update_damage_report(
    report_id: int,
    data: DamageReportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(DamageReport).filter(DamageReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte de daño no encontrado")

    if not can_edit_record(report, current_user):
        raise HTTPException(status_code=403, detail="No tienes permiso para modificar este reporte")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(report, key, value)
    db.commit()
    db.refresh(report)
    return report


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_damage_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(DamageReport).filter(DamageReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte de daño no encontrado")

    if not can_delete_record(report, current_user):
        raise HTTPException(status_code=403, detail="No tienes permiso para eliminar este reporte")

    db.delete(report)
    db.commit()