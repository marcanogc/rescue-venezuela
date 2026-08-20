"""
Database models for Rescate Venezuela
Covers all 14 categories of rescue management
"""

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text,
    ForeignKey, JSON, Enum as SAEnum, Date, Time
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from datetime import datetime

from app.database import Base


# ==================== Enums ====================

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    EDITOR = "editor"       # Can edit all records
    RESCUER = "rescuer"
    VOLUNTEER = "volunteer"
    COORDINATOR = "coordinator"
    VIEWER = "viewer"       # Read-only, can only see own records
    REPORTER = "reporter"   # Low-level: can create and edit own records only


class PersonStatus(str, enum.Enum):
    MISSING = "missing"
    FOUND = "found"
    DECEASED = "deceased"
    IN_HOSPITAL = "in_hospital"
    IN_SHELTER = "in_shelter"


class DamageSeverity(str, enum.Enum):
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"
    COLLAPSED = "collapsed"


class InspectionStatus(str, enum.Enum):
    PENDING = "pending"
    SAFE = "safe"
    UNSAFE = "unsafe"
    NEEDS_REPAIR = "needs_repair"


class SupplyType(str, enum.Enum):
    FOOD = "food"
    WATER = "water"
    MEDICINE = "medicine"
    CLOTHING = "clothing"
    BLANKETS = "blankets"
    TOOLS = "tools"
    HYGIENE = "hygiene"
    OTHER = "other"


class UrgencyLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# ==================== User & Auth ====================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String(50), unique=True, nullable=True)
    google_id = Column(String(100), unique=True, nullable=True)
    auth_provider = Column(String(20), default="telegram")  # google | telegram | email
    username = Column(String(100), unique=True, index=True)
    email = Column(String(255), unique=True, nullable=True)
    hashed_password = Column(String(255), nullable=True)
    full_name = Column(String(255))
    phone = Column(String(20), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    role = Column(SAEnum(UserRole), default=UserRole.REPORTER)
    is_active = Column(Boolean, default=True)
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    last_seen = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    # Relationships
    damage_reports = relationship("DamageReport", back_populates="reporter", foreign_keys="DamageReport.reporter_id")
    habitability_inspections = relationship("HabitabilityInspection", back_populates="inspector", foreign_keys="HabitabilityInspection.inspector_id")


# ==================== 01 - Missing Persons ====================

class MissingPerson(Base):
    __tablename__ = "missing_persons"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(255), index=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    id_document = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    last_seen_location = Column(String(500), nullable=True)
    last_seen_date = Column(DateTime, nullable=True)
    last_seen_lat = Column(Float, nullable=True)
    last_seen_lng = Column(Float, nullable=True)
    status = Column(SAEnum(PersonStatus), default=PersonStatus.MISSING)
    photo_url = Column(String(500), nullable=True)
    reporter_name = Column(String(255), nullable=True)
    reporter_phone = Column(String(20), nullable=True)
    reporter_telegram = Column(String(100), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 02 - Damage Reports ====================

class DamageReport(Base):
    __tablename__ = "damage_reports"

    id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reporter_name = Column(String(255), nullable=True)
    reporter_phone = Column(String(20), nullable=True)
    location_address = Column(String(500))
    location_lat = Column(Float)
    location_lng = Column(Float)
    severity = Column(SAEnum(DamageSeverity), default=DamageSeverity.MODERATE)
    description = Column(Text)
    building_type = Column(String(100), nullable=True)
    floors = Column(Integer, nullable=True)
    people_affected = Column(Integer, nullable=True)
    casualties = Column(Integer, nullable=True)
    needs_evacuation = Column(Boolean, default=False)
    photos = Column(JSON, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_verified = Column(Boolean, default=False)
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    reporter = relationship("User", back_populates="damage_reports", foreign_keys=[reporter_id])


# ==================== 03 - Volunteers & Rescue ====================

class Volunteer(Base):
    __tablename__ = "volunteers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    full_name = Column(String(255))
    phone = Column(String(20))
    telegram_username = Column(String(100), nullable=True)
    skills = Column(JSON, nullable=True)
    availability = Column(String(100), nullable=True)
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    assigned_zone = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_available = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 04 - Habitability Inspections ====================

class HabitabilityInspection(Base):
    __tablename__ = "habitability_inspections"

    id = Column(Integer, primary_key=True, index=True)
    inspector_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    inspector_name = Column(String(255), nullable=True)
    property_address = Column(String(500))
    location_lat = Column(Float)
    location_lng = Column(Float)
    status = Column(SAEnum(InspectionStatus), default=InspectionStatus.PENDING)
    structural_damage = Column(Text, nullable=True)
    electrical_damage = Column(Text, nullable=True)
    water_damage = Column(Text, nullable=True)
    gas_leak = Column(Boolean, default=False)
    is_habitable = Column(Boolean, default=True)
    recommendations = Column(Text, nullable=True)
    photos = Column(JSON, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    inspector = relationship("User", back_populates="habitability_inspections", foreign_keys=[inspector_id])


# ==================== 05 - Collection Centers ====================

class CollectionCenter(Base):
    __tablename__ = "collection_centers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    description = Column(Text, nullable=True)
    address = Column(String(500))
    location_lat = Column(Float)
    location_lng = Column(Float)
    contact_name = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    operating_hours = Column(String(200), nullable=True)
    accepts_supplies = Column(JSON, nullable=True)
    current_capacity = Column(Integer, nullable=True)
    max_capacity = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 06 - Supplies by Zone ====================

class Supply(Base):
    __tablename__ = "supplies"

    id = Column(Integer, primary_key=True, index=True)
    supply_type = Column(SAEnum(SupplyType))
    name = Column(String(255))
    description = Column(Text, nullable=True)
    quantity = Column(Integer)
    unit = Column(String(50))
    urgency = Column(SAEnum(UrgencyLevel), default=UrgencyLevel.MEDIUM)
    location_zone = Column(String(255))
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    collection_center_id = Column(Integer, ForeignKey("collection_centers.id"), nullable=True)
    needs_transport = Column(Boolean, default=False)
    contact_name = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 07 - Donations ====================

class Donation(Base):
    __tablename__ = "donations"

    id = Column(Integer, primary_key=True, index=True)
    donor_name = Column(String(255), nullable=True)
    donor_telegram = Column(String(100), nullable=True)
    amount = Column(Float, nullable=True)
    currency = Column(String(10), default="USD")
    supply_type = Column(SAEnum(SupplyType), nullable=True)
    supply_quantity = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    destination = Column(String(255), nullable=True)
    is_delivered = Column(Boolean, default=False)
    delivery_date = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 08 - Food Centers ====================

class FoodCenter(Base):
    __tablename__ = "food_centers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    address = Column(String(500))
    location_lat = Column(Float)
    location_lng = Column(Float)
    contact_name = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    meals_per_day = Column(Integer, nullable=True)
    capacity = Column(Integer, nullable=True)
    current_occupancy = Column(Integer, nullable=True)
    operating_hours = Column(String(200), nullable=True)
    needs_supplies = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 09 - Shelters ====================

class Shelter(Base):
    __tablename__ = "shelters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255))
    address = Column(String(500))
    location_lat = Column(Float)
    location_lng = Column(Float)
    contact_name = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    capacity = Column(Integer)
    current_occupancy = Column(Integer, default=0)
    accepts_pets = Column(Boolean, default=False)
    has_medical = Column(Boolean, default=False)
    has_food = Column(Boolean, default=False)
    has_water = Column(Boolean, default=False)
    has_electricity = Column(Boolean, default=False)
    operating_hours = Column(String(200), nullable=True)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 10 - Hospital Patients ====================

class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(255), index=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    id_document = Column(String(50), nullable=True)
    hospital_name = Column(String(255))
    hospital_address = Column(String(500), nullable=True)
    hospital_lat = Column(Float, nullable=True)
    hospital_lng = Column(Float, nullable=True)
    condition = Column(String(500), nullable=True)
    severity = Column(SAEnum(UrgencyLevel), default=UrgencyLevel.MEDIUM)
    needs_evacuation = Column(Boolean, default=False)
    contact_family = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 11 - Pets ====================

class Pet(Base):
    __tablename__ = "pets"

    id = Column(Integer, primary_key=True, index=True)
    pet_type = Column(String(50))
    name = Column(String(255), nullable=True)
    breed = Column(String(100), nullable=True)
    color = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="lost")
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    last_seen_location = Column(String(500), nullable=True)
    photo_url = Column(String(500), nullable=True)
    owner_name = Column(String(255), nullable=True)
    owner_phone = Column(String(20), nullable=True)
    rescuer_name = Column(String(255), nullable=True)
    rescuer_phone = Column(String(20), nullable=True)
    shelter_id = Column(Integer, ForeignKey("shelters.id"), nullable=True)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 12 - Logistics ====================

class Logistics(Base):
    __tablename__ = "logistics"

    id = Column(Integer, primary_key=True, index=True)
    transport_type = Column(String(100))
    driver_name = Column(String(255), nullable=True)
    driver_phone = Column(String(20), nullable=True)
    vehicle_plate = Column(String(20), nullable=True)
    capacity_kg = Column(Float, nullable=True)
    current_location_lat = Column(Float, nullable=True)
    current_location_lng = Column(Float, nullable=True)
    origin = Column(String(255))
    destination = Column(String(255))
    destination_lat = Column(Float, nullable=True)
    destination_lng = Column(Float, nullable=True)
    route_status = Column(String(50), default="pending")
    supplies_on_board = Column(JSON, nullable=True)
    estimated_arrival = Column(DateTime, nullable=True)
    is_available = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 13 - Medical & Psychological Support ====================

class MedicalSupport(Base):
    __tablename__ = "medical_support"

    id = Column(Integer, primary_key=True, index=True)
    support_type = Column(String(50))
    provider_name = Column(String(255))
    provider_type = Column(String(100))
    specialty = Column(String(255), nullable=True)
    phone = Column(String(20))
    address = Column(String(500), nullable=True)
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    is_mobile = Column(Boolean, default=False)
    availability = Column(String(200), nullable=True)
    is_available = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    source_url = Column(String(500), nullable=True)
    external_id = Column(String(100), nullable=True)
    is_synced = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


# ==================== 14 - Heatmap Data ====================

class HeatmapData(Base):
    __tablename__ = "heatmap_data"

    id = Column(Integer, primary_key=True, index=True)
    zone_name = Column(String(255), index=True)
    location_lat = Column(Float)
    location_lng = Column(Float)
    category = Column(String(100))
    intensity = Column(Float, default=1.0)
    severity_score = Column(Float, default=0.0)
    report_count = Column(Integer, default=1)
    last_updated = Column(DateTime, server_default=func.now())
    extra_data = Column(JSON, nullable=True)


# ==================== Sync Log ====================

class SyncLog(Base):
    __tablename__ = "sync_logs"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(100))
    table_name = Column(String(100))
    record_id = Column(Integer)
    action = Column(String(20))
    payload = Column(JSON, nullable=True)
    synced_at = Column(DateTime, server_default=func.now())
    status = Column(String(20), default="pending")