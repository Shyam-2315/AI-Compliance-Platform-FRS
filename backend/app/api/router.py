from fastapi import APIRouter

from app.api.routes import auth, claims, dashboard, patients, providers

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(providers.router, prefix="/providers", tags=["providers"])
api_router.include_router(patients.router, prefix="/patients", tags=["patients"])
api_router.include_router(claims.router, prefix="/claims", tags=["claims"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
