"""
Rescate Venezuela - Backend API
FastAPI application entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.config import settings
from app.database import engine, Base
from app.routes import api_router

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Rescate Venezuela",
    description="API para gestión de equipo de rescate, insumos y mapa de calor",
    version="1.0.0",
)

# CORS configuration
cors_origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]
if not cors_origins:
    cors_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "1.0.0"}

# Include API routes (these take priority over static files)
app.include_router(api_router, prefix="/api")

# Serve static files (frontend PWA)
# __file__ is backend/app/main.py -> go up 2 levels to project root
backend_dir = os.path.dirname(os.path.dirname(__file__))  # backend/
project_root = os.path.dirname(backend_dir)  # rescue-venezuela/
frontend_path = os.path.join(project_root, "frontend")
if os.path.exists(frontend_path):
    from fastapi.responses import FileResponse
    
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str = ""):
        """Serve frontend SPA - all non-API routes serve index.html"""
        if not full_path:
            full_path = "index.html"
        file_path = os.path.normpath(os.path.join(frontend_path, full_path))
        # Security: ensure we don't serve files outside frontend directory
        if not file_path.startswith(os.path.normpath(frontend_path)):
            return {"detail": "Forbidden"}
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        # SPA fallback: serve index.html for any non-file route
        index_path = os.path.join(frontend_path, "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
        return {"detail": "Not Found"}
