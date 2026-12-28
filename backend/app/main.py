from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    adaptive,
    auth,
    calendar,
    copilot,
    dashboard,
    goals,
    habits,
    health,
    insights,
    life_areas,
    memory,
    projects,
    tasks,
    users,
)
from app.core.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.app_name} API",
        description="Adaptive Personal Operating System — Backend API",
        version="0.5.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.api_v1_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(users.router, prefix=prefix)
    app.include_router(life_areas.router, prefix=prefix)
    app.include_router(goals.router, prefix=prefix)
    app.include_router(projects.router, prefix=prefix)
    app.include_router(tasks.router, prefix=prefix)
    app.include_router(calendar.router, prefix=prefix)
    app.include_router(habits.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(adaptive.router, prefix=prefix)
    app.include_router(copilot.router, prefix=prefix)
    app.include_router(memory.router, prefix=prefix)
    app.include_router(insights.router, prefix=prefix)

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "tagline": "Your life changes. Your system adapts.",
            "docs": "/docs",
        }

    return app


app = create_app()
