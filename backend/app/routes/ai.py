"""
AI routes for zone analysis and provider health.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.ai.engine import ai_engine
from app.database import get_db
from app.models.models import (
    CollectionCenter,
    DamageReport,
    MissingPerson,
    Shelter,
    Supply,
    User,
    Volunteer,
    HabitabilityInspection,
    Donation,
    FoodCenter,
    Patient,
    Pet,
    Logistics,
    MedicalSupport,
    HeatmapData,
)

router = APIRouter()


class AnalyzeZoneRequest(BaseModel):
    zone_name: str


class ChatRequest(BaseModel):
    message: str
    zone_name: Optional[str] = None
    include_recent_context: bool = True


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    return value


def _serialize_row(row: Any) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    for column in row.__table__.columns:
        value = getattr(row, column.name)
        if isinstance(value, str) and len(value) > 220:
            value = f"{value[:220]}..."
        data[column.name] = _serialize_value(value)
    return data


def _apply_zone_filter(query: Any, model: Any, zone_filter: Optional[str]) -> Any:
    if not zone_filter:
        return query

    candidate_columns = [
        "location_zone",
        "location_address",
        "last_seen_location",
        "address",
        "origin",
        "destination",
        "hospital_address",
        "property_address",
        "assigned_zone",
    ]
    conditions = [getattr(model, c).ilike(zone_filter) for c in candidate_columns if hasattr(model, c)]
    if not conditions:
        return query
    return query.filter(or_(*conditions))


def _latest_records(query: Any, model: Any, limit: int = 5) -> List[Any]:
    if hasattr(model, "created_at"):
        return query.order_by(getattr(model, "created_at").desc()).limit(limit).all()
    return query.limit(limit).all()


@router.get("/status", response_model=Dict[str, Any])
async def ai_status() -> Dict[str, Any]:
    """Return current AI provider status."""
    return {
        "available": ai_engine.is_available(),
        "provider": ai_engine.provider,
        "model": ai_engine.nvidia_model if ai_engine.provider == "nvidia" else ai_engine.model_name,
        "checked_at": datetime.utcnow().isoformat(),
    }


@router.post("/analyze-zone", response_model=Dict[str, Any])
async def analyze_zone(payload: AnalyzeZoneRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Analyze a zone using configured AI provider."""
    zone_filter = f"%{payload.zone_name}%"

    damage_reports: List[DamageReport] = (
        db.query(DamageReport)
        .filter(DamageReport.location_address.ilike(zone_filter))
        .order_by(DamageReport.created_at.desc())
        .limit(25)
        .all()
    )
    missing_persons: List[MissingPerson] = (
        db.query(MissingPerson)
        .filter(MissingPerson.last_seen_location.ilike(zone_filter))
        .order_by(MissingPerson.created_at.desc())
        .limit(25)
        .all()
    )
    supplies: List[Supply] = (
        db.query(Supply)
        .filter(Supply.location_zone.ilike(zone_filter))
        .order_by(Supply.created_at.desc())
        .limit(25)
        .all()
    )
    collection_centers: List[CollectionCenter] = (
        db.query(CollectionCenter)
        .filter(CollectionCenter.address.ilike(zone_filter))
        .limit(10)
        .all()
    )
    shelters: List[Shelter] = (
        db.query(Shelter)
        .filter(Shelter.address.ilike(zone_filter))
        .limit(10)
        .all()
    )

    zone_data = {
        "damage_reports": [
            {
                "severity": d.severity.value if hasattr(d.severity, "value") else d.severity,
                "location": d.location_address,
                "needs_evacuation": d.needs_evacuation,
                "people_affected": d.people_affected,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in damage_reports
        ],
        "missing_persons": [
            {
                "full_name": p.full_name,
                "age": p.age,
                "gender": p.gender,
                "last_seen_location": p.last_seen_location,
                "status": p.status.value if hasattr(p.status, "value") else p.status,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in missing_persons
        ],
        "supplies": [
            {
                "name": s.name,
                "supply_type": s.supply_type.value if hasattr(s.supply_type, "value") else s.supply_type,
                "quantity": s.quantity,
                "unit": s.unit,
                "urgency": s.urgency.value if hasattr(s.urgency, "value") else s.urgency,
                "location_zone": s.location_zone,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in supplies
        ],
        "collection_centers": [
            {
                "name": c.name,
                "address": c.address,
                "contact_phone": c.contact_phone,
                "operating_hours": c.operating_hours,
            }
            for c in collection_centers
        ],
        "shelters": [
            {
                "name": s.name,
                "address": s.address,
                "capacity": s.capacity,
                "current_occupancy": s.current_occupancy,
                "accepts_pets": s.accepts_pets,
                "has_medical": s.has_medical,
            }
            for s in shelters
        ],
    }

    return await ai_engine.analyze_zone(payload.zone_name, zone_data)


@router.post("/chat", response_model=Dict[str, Any])
async def chat_assistant(payload: ChatRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Chat with rescue AI assistant using recent operational and Telegram-related context."""
    zone_filter = f"%{payload.zone_name}%" if payload.zone_name else None

    damage_query = db.query(DamageReport).order_by(DamageReport.created_at.desc())
    missing_query = db.query(MissingPerson).order_by(MissingPerson.created_at.desc())
    supply_query = db.query(Supply).order_by(Supply.created_at.desc())

    if zone_filter:
        damage_query = damage_query.filter(DamageReport.location_address.ilike(zone_filter))
        missing_query = missing_query.filter(MissingPerson.last_seen_location.ilike(zone_filter))
        supply_query = supply_query.filter(Supply.location_zone.ilike(zone_filter))

    damage_reports: List[DamageReport] = damage_query.limit(15).all()
    missing_persons: List[MissingPerson] = missing_query.limit(15).all()
    supplies: List[Supply] = supply_query.limit(15).all()

    active_telegram_users = db.query(User).filter(User.telegram_id.isnot(None), User.is_active == True).count()
    telegram_volunteers = db.query(Volunteer).filter(Volunteer.telegram_username.isnot(None)).count()

    recent_telegram_missing = (
        db.query(MissingPerson)
        .filter(MissingPerson.reporter_telegram.isnot(None))
        .order_by(MissingPerson.created_at.desc())
        .limit(10)
        .all()
    )

    table_models = {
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
        "heatmap_data": HeatmapData,
    }

    counts_by_table: Dict[str, int] = {}
    recent_records_by_table: Dict[str, List[Dict[str, Any]]] = {}
    for table_name, model in table_models.items():
        query = db.query(model)
        query = _apply_zone_filter(query, model, zone_filter)
        counts_by_table[table_name] = query.count()
        recent_rows = _latest_records(query, model, limit=5)
        recent_records_by_table[table_name] = [_serialize_row(r) for r in recent_rows]

    context_data: Dict[str, Any] = {
        "zone_filter": payload.zone_name,
        "summary": {
            "damage_reports_count": len(damage_reports),
            "missing_persons_count": len(missing_persons),
            "supplies_count": len(supplies),
            "active_telegram_users": active_telegram_users,
            "telegram_volunteers": telegram_volunteers,
            "telegram_missing_reports": len(recent_telegram_missing),
        },
        "recent_damage_reports": [
            {
                "severity": d.severity.value if hasattr(d.severity, "value") else d.severity,
                "location": d.location_address,
                "needs_evacuation": d.needs_evacuation,
                "people_affected": d.people_affected,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in damage_reports
        ],
        "recent_missing_persons": [
            {
                "full_name": p.full_name,
                "last_seen_location": p.last_seen_location,
                "status": p.status.value if hasattr(p.status, "value") else p.status,
                "reporter_telegram": p.reporter_telegram,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in missing_persons
        ],
        "recent_supplies": [
            {
                "name": s.name,
                "quantity": s.quantity,
                "unit": s.unit,
                "urgency": s.urgency.value if hasattr(s.urgency, "value") else s.urgency,
                "location_zone": s.location_zone,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in supplies
        ],
        "recent_telegram_reports": [
            {
                "full_name": p.full_name,
                "last_seen_location": p.last_seen_location,
                "reporter_telegram": p.reporter_telegram,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in recent_telegram_missing
        ],
        "global_registry": {
            "counts_by_table": counts_by_table,
            "recent_records_by_table": recent_records_by_table,
        },
    }

    if not payload.include_recent_context:
        context_data = {
            "zone_filter": payload.zone_name,
            "summary": context_data["summary"],
            "global_registry": {
                "counts_by_table": counts_by_table,
            },
        }

    return await ai_engine.rescue_chat(payload.message, context_data)
