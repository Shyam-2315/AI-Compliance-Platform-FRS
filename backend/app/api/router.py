from fastapi import APIRouter

from app.api.routes import (
    admin,
    audit_logs,
    auth,
    claims,
    dashboard,
    masters,
    notifications,
    patients,
    permissions,
    providers,
    public,
    reports,
    roles,
    team,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(public.router, prefix="/public", tags=["public"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(team.router, prefix="/team", tags=["team"])
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(permissions.router, prefix="/permissions", tags=["permissions"])
api_router.include_router(audit_logs.router, prefix="/audit-logs", tags=["audit-logs"])
api_router.include_router(masters.router, prefix="/masters", tags=["masters"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(providers.router, prefix="/providers", tags=["providers"])
api_router.include_router(patients.router, prefix="/patients", tags=["patients"])
api_router.include_router(claims.router, prefix="/claims", tags=["claims"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
