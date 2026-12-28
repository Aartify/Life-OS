from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.memory_insights import InsightsOverviewResponse, WeeklyReviewResponse
from app.services.insights_service import InsightsService

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/overview", response_model=InsightsOverviewResponse)
def get_insights_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InsightsOverviewResponse:
    return InsightsService(db).get_overview(current_user.id)


@router.get("/weekly-review", response_model=WeeklyReviewResponse)
def get_weekly_review(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WeeklyReviewResponse:
    return InsightsService(db).get_weekly_review(current_user.id)
