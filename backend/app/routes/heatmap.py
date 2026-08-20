"""
Heatmap API routes (Categoría 14) - Mapa de Calor
Aggregates data from all categories to generate heatmap data
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta

from app.database import get_db
from app.models.models import (
    HeatmapData, DamageReport, MissingPerson, Supply,
    DamageSeverity, PersonStatus, UrgencyLevel,
)

router = APIRouter()


class HeatmapPoint(BaseModel):
    lat: float
    lng: float
    intensity: float
    category: str
    zone_name: str
    report_count: int
    severity_score: float


class HeatmapResponse(BaseModel):
    points: List[HeatmapPoint]
    total_reports: int
    last_updated: datetime


@router.get("/", response_model=HeatmapResponse)
async def get_heatmap(
    category: Optional[str] = Query(None, description="Filter by category: damage, missing, supply_need, all"),
    zone: Optional[str] = Query(None),
    hours_ago: Optional[int] = Query(None, description="Only data from last N hours"),
    db: Session = Depends(get_db),
):
    """Get heatmap data aggregated from all categories"""
    query = db.query(HeatmapData)

    if category and category != "all":
        query = query.filter(HeatmapData.category == category)
    if zone:
        query = query.filter(HeatmapData.zone_name.ilike(f"%{zone}%"))
    if hours_ago:
        cutoff = datetime.utcnow() - timedelta(hours=hours_ago)
        query = query.filter(HeatmapData.last_updated >= cutoff)

    results = query.order_by(HeatmapData.intensity.desc()).all()

    points = [
        HeatmapPoint(
            lat=r.location_lat,
            lng=r.location_lng,
            intensity=r.intensity,
            category=r.category,
            zone_name=r.zone_name,
            report_count=r.report_count,
            severity_score=r.severity_score,
        )
        for r in results
    ]

    total = len(points)
    last_updated = datetime.utcnow()
    if results:
        last_updated = max(r.last_updated for r in results)

    return HeatmapResponse(
        points=points,
        total_reports=total,
        last_updated=last_updated,
    )


@router.post("/refresh", response_model=dict)
async def refresh_heatmap(db: Session = Depends(get_db)):
    """
    Recalculate heatmap data from all sources.
    This should be called periodically or after data updates.
    """
    # Clear existing heatmap data
    db.query(HeatmapData).delete()

    now = datetime.utcnow()

    # 1. Damage Reports -> heatmap
    damage_data = db.query(
        DamageReport.location_lat,
        DamageReport.location_lng,
        DamageReport.severity,
        func.count(DamageReport.id).label('count'),
    ).group_by(
        DamageReport.location_lat,
        DamageReport.location_lng,
        DamageReport.severity,
    ).all()

    severity_weights = {
        DamageSeverity.MINOR: 0.3,
        DamageSeverity.MODERATE: 0.5,
        DamageSeverity.SEVERE: 0.8,
        DamageSeverity.COLLAPSED: 1.0,
    }

    for d in damage_data:
        intensity = severity_weights.get(d.severity, 0.5) * min(d.count / 5.0, 1.0)
        hm = HeatmapData(
            zone_name=f"damage_{d.location_lat}_{d.location_lng}",
            location_lat=d.location_lat,
            location_lng=d.location_lng,
            category="damage",
            intensity=min(intensity, 1.0),
            severity_score=severity_weights.get(d.severity, 0.5),
            report_count=d.count,
            last_updated=now,
        )
        db.add(hm)

    # 2. Missing Persons -> heatmap
    missing_data = db.query(
        MissingPerson.last_seen_lat,
        MissingPerson.last_seen_lng,
        func.count(MissingPerson.id).label('count'),
    ).filter(
        MissingPerson.status == PersonStatus.MISSING,
        MissingPerson.last_seen_lat.isnot(None),
        MissingPerson.last_seen_lng.isnot(None),
    ).group_by(
        MissingPerson.last_seen_lat,
        MissingPerson.last_seen_lng,
    ).all()

    for m in missing_data:
        intensity = min(m.count / 10.0, 1.0)
        hm = HeatmapData(
            zone_name=f"missing_{m.last_seen_lat}_{m.last_seen_lng}",
            location_lat=m.last_seen_lat,
            location_lng=m.last_seen_lng,
            category="missing",
            intensity=intensity,
            severity_score=intensity,
            report_count=m.count,
            last_updated=now,
        )
        db.add(hm)

    # 3. Supplies (high urgency) -> heatmap
    supply_data = db.query(
        Supply.location_lat,
        Supply.location_lng,
        Supply.urgency,
        func.count(Supply.id).label('count'),
    ).filter(
        Supply.location_lat.isnot(None),
        Supply.location_lng.isnot(None),
    ).group_by(
        Supply.location_lat,
        Supply.location_lng,
        Supply.urgency,
    ).all()

    urgency_weights = {
        UrgencyLevel.LOW: 0.2,
        UrgencyLevel.MEDIUM: 0.5,
        UrgencyLevel.HIGH: 0.8,
        UrgencyLevel.CRITICAL: 1.0,
    }

    for s in supply_data:
        intensity = urgency_weights.get(s.urgency, 0.5) * min(s.count / 5.0, 1.0)
        hm = HeatmapData(
            zone_name=f"supply_{s.location_lat}_{s.location_lng}",
            location_lat=s.location_lat,
            location_lng=s.location_lng,
            category="supply_need",
            intensity=min(intensity, 1.0),
            severity_score=urgency_weights.get(s.urgency, 0.5),
            report_count=s.count,
            last_updated=now,
        )
        db.add(hm)

    db.commit()

    total_points = db.query(HeatmapData).count()
    return {
        "status": "ok",
        "points_generated": total_points,
        "message": f"Heatmap refreshed with {total_points} data points",
    }


@router.get("/categories", response_model=List[str])
async def get_heatmap_categories(db: Session = Depends(get_db)):
    """Get available heatmap categories"""
    categories = db.query(HeatmapData.category).distinct().all()
    return [c[0] for c in categories if c[0]]