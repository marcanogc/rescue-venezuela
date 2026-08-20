"""
Donations API routes (Categoría 07)
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models.models import Donation, SupplyType
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class DonationCreate(BaseModel):
    donor_name: Optional[str] = None
    donor_telegram: Optional[str] = None
    amount: Optional[float] = None
    currency: str = "USD"
    supply_type: Optional[SupplyType] = None
    supply_quantity: Optional[int] = None
    description: Optional[str] = None
    destination: Optional[str] = None
    source_url: Optional[str] = None


class DonationUpdate(BaseModel):
    is_delivered: Optional[bool] = None
    delivery_date: Optional[datetime] = None
    destination: Optional[str] = None


class DonationResponse(BaseModel):
    id: int
    donor_name: Optional[str]
    donor_telegram: Optional[str]
    amount: Optional[float]
    currency: str
    supply_type: Optional[str]
    supply_quantity: Optional[int]
    description: Optional[str]
    destination: Optional[str]
    is_delivered: bool
    delivery_date: Optional[datetime]
    source_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[DonationResponse])
async def list_donations(
    delivered: Optional[bool] = Query(None),
    supply_type: Optional[SupplyType] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    query = db.query(Donation)
    if delivered is not None:
        query = query.filter(Donation.is_delivered == delivered)
    if supply_type:
        query = query.filter(Donation.supply_type == supply_type)
    return query.order_by(Donation.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{donation_id}", response_model=DonationResponse)
async def get_donation(donation_id: int, db: Session = Depends(get_db)):
    donation = db.query(Donation).filter(Donation.id == donation_id).first()
    if not donation:
        raise HTTPException(status_code=404, detail="Donation not found")
    return donation


@router.post("/", response_model=DonationResponse, status_code=status.HTTP_201_CREATED)
async def create_donation(
    data: DonationCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    donation = Donation(**data.model_dump())
    db.add(donation)
    db.commit()
    db.refresh(donation)
    return donation


@router.put("/{donation_id}", response_model=DonationResponse)
async def update_donation(
    donation_id: int,
    data: DonationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    donation = db.query(Donation).filter(Donation.id == donation_id).first()
    if not donation:
        raise HTTPException(status_code=404, detail="Donation not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(donation, key, value)
    db.commit()
    db.refresh(donation)
    return donation


@router.delete("/{donation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_donation(
    donation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    donation = db.query(Donation).filter(Donation.id == donation_id).first()
    if not donation:
        raise HTTPException(status_code=404, detail="Donation not found")
    db.delete(donation)
    db.commit()