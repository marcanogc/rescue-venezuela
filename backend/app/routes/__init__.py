from fastapi import APIRouter

from app.routes import (
    ai,
    auth,
    admin,
    missing_persons,
    damage_reports,
    volunteers,
    habitability,
    collection_centers,
    supplies,
    donations,
    food_centers,
    shelters,
    patients,
    pets,
    logistics,
    medical_support,
    heatmap,
    sync,
)

api_router = APIRouter()

api_router.include_router(ai.router, prefix="/ai", tags=["AI"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_router.include_router(missing_persons.router, prefix="/missing-persons", tags=["Missing Persons"])
api_router.include_router(damage_reports.router, prefix="/damage-reports", tags=["Damage Reports"])
api_router.include_router(volunteers.router, prefix="/volunteers", tags=["Volunteers"])
api_router.include_router(habitability.router, prefix="/habitability", tags=["Habitability"])
api_router.include_router(collection_centers.router, prefix="/collection-centers", tags=["Collection Centers"])
api_router.include_router(supplies.router, prefix="/supplies", tags=["Supplies"])
api_router.include_router(donations.router, prefix="/donations", tags=["Donations"])
api_router.include_router(food_centers.router, prefix="/food-centers", tags=["Food Centers"])
api_router.include_router(shelters.router, prefix="/shelters", tags=["Shelters"])
api_router.include_router(patients.router, prefix="/patients", tags=["Patients"])
api_router.include_router(pets.router, prefix="/pets", tags=["Pets"])
api_router.include_router(logistics.router, prefix="/logistics", tags=["Logistics"])
api_router.include_router(medical_support.router, prefix="/medical-support", tags=["Medical Support"])
api_router.include_router(heatmap.router, prefix="/heatmap", tags=["Heatmap"])
api_router.include_router(sync.router, prefix="/sync", tags=["Sync"])
