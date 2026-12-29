from fastapi import APIRouter
from sqlalchemy import inspect

from app.core.config import settings
from app.database.session import check_database_connection, engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, object]:
    db_ok = check_database_connection()
    schema_ready = False
    if db_ok:
        try:
            schema_ready = inspect(engine).has_table("users")
        except Exception:
            schema_ready = False

    return {
        "status": "ok" if (db_ok and schema_ready) else "degraded",
        "service": settings.app_name,
        "environment": settings.environment,
        "database": "connected" if db_ok else "unreachable",
        "schema_initialized": schema_ready,
    }
