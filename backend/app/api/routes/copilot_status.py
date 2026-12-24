from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(prefix="/copilot", tags=["copilot"])


@router.get("/status")
def copilot_status() -> dict[str, object]:
    """Report AI Copilot configuration status without leaking secrets."""
    return {
        "configured": settings.llm_configured,
        "provider": settings.llm_provider,
        "model": settings.llm_model or None,
        "message": (
            "AI Copilot provider is configured."
            if settings.llm_configured
            else "No LLM API key is configured. Set LLM_PROVIDER and LLM_API_KEY in .env to enable AI Copilot in Phase 4."
        ),
    }
