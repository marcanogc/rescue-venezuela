"""
Sync API routes - Offline-first synchronization engine
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime
import json

from app.database import get_db
from app.models.models import SyncLog
from app.utils.auth import get_current_user
from app.models.models import User

router = APIRouter()


class SyncRecord(BaseModel):
    table_name: str
    record_id: Optional[int] = None
    action: str  # create, update, delete
    payload: Dict[str, Any]
    client_timestamp: Optional[datetime] = None


class SyncRequest(BaseModel):
    device_id: str
    records: List[SyncRecord]
    last_sync_at: Optional[datetime] = None


class SyncResponse(BaseModel):
    status: str
    synced_count: int
    failed_count: int
    errors: List[str] = []
    server_timestamp: datetime


# Map table names to model classes
TABLE_MODELS = {}


def get_model_for_table(table_name: str):
    """Get SQLAlchemy model class for a table name"""
    from app.models.models import (
        MissingPerson, DamageReport, Volunteer, HabitabilityInspection,
        CollectionCenter, Supply, Donation, FoodCenter, Shelter,
        Patient, Pet, Logistics, MedicalSupport,
    )
    models = {
        "missing_persons": MissingPerson,
        "damage_reports": DamageReport,
        "volunteers": Volunteer,
        "habitability_inspections": HabitabilityInspection,
        "collection_centers": CollectionCenter,
        "supplies": Supply,
        "donations": Donation,
        "food_centers": FoodCenter,
        "shelters": Shelter,
        "patients": Patient,
        "pets": Pet,
        "logistics": Logistics,
        "medical_support": MedicalSupport,
    }
    return models.get(table_name)


@router.post("/push", response_model=SyncResponse)
async def sync_push(
    request: SyncRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Push offline records to the server.
    Called by the PWA when connectivity is restored.
    """
    synced = 0
    failed = 0
    errors = []

    for record in request.records:
        try:
            model_class = get_model_for_table(record.table_name)
            if not model_class:
                errors.append(f"Unknown table: {record.table_name}")
                failed += 1
                continue

            payload = record.payload

            if record.action == "create":
                obj = model_class(**payload)
                obj.is_synced = True
                db.add(obj)
                db.flush()
                new_id = obj.id

            elif record.action == "update":
                obj = db.query(model_class).filter(
                    model_class.id == record.record_id
                ).first()
                if obj:
                    for key, value in payload.items():
                        if hasattr(obj, key) and key not in ("id", "created_at"):
                            setattr(obj, key, value)
                    obj.is_synced = True
                else:
                    errors.append(f"{record.table_name}#{record.record_id} not found")
                    failed += 1
                    continue

            elif record.action == "delete":
                obj = db.query(model_class).filter(
                    model_class.id == record.record_id
                ).first()
                if obj:
                    db.delete(obj)
                else:
                    errors.append(f"{record.table_name}#{record.record_id} not found")
                    failed += 1
                    continue

            # Log sync
            sync_log = SyncLog(
                device_id=request.device_id,
                table_name=record.table_name,
                record_id=record.record_id or 0,
                action=record.action,
                payload=payload,
                status="synced",
            )
            db.add(sync_log)
            synced += 1

        except Exception as e:
            errors.append(f"Error syncing {record.table_name}: {str(e)}")
            failed += 1

    db.commit()

    return SyncResponse(
        status="ok" if failed == 0 else "partial",
        synced_count=synced,
        failed_count=failed,
        errors=errors,
        server_timestamp=datetime.utcnow(),
    )


@router.post("/pull")
async def sync_pull(
    request: SyncRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Pull updates from the server since last sync.
    Returns all records updated after last_sync_at.
    """
    if not request.last_sync_at:
        return {"status": "ok", "records": [], "message": "First sync, no updates"}

    results = {}

    # Get all table models
    table_names = [
        "missing_persons", "damage_reports", "volunteers",
        "habitability_inspections", "collection_centers", "supplies",
        "donations", "food_centers", "shelters", "patients",
        "pets", "logistics", "medical_support",
    ]

    for table_name in table_names:
        model_class = get_model_for_table(table_name)
        if not model_class:
            continue

        # Get records updated after last_sync
        records = db.query(model_class).filter(
            model_class.updated_at > request.last_sync_at
        ).all()

        if records:
            results[table_name] = [
                {c.name: getattr(r, c.name) for c in model_class.__table__.columns}
                for r in records
            ]

    return {
        "status": "ok",
        "records": results,
        "server_timestamp": datetime.utcnow(),
    }