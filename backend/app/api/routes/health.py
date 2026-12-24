from fastapi import APIRouter

from app.core.config import settings
from app.database.session import check_database_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    db_ok = check_database_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "environment": settings.environment,
        "database": "connected" if db_ok else "unreachable",
    }
