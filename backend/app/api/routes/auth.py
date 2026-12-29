from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
        **({"domain": settings.cookie_domain} if settings.cookie_domain else {}),
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> UserRead:
    user, token = AuthService(db).register(payload)
    _set_session_cookie(response, token)
    return UserRead.model_validate(user)


@router.post("/login", response_model=UserRead)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> UserRead:
    user, token = AuthService(db).authenticate(payload)
    _set_session_cookie(response, token)
    return UserRead.model_validate(user)


@router.post("/token", response_model=TokenResponse)
def issue_bearer_token(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Issue a Bearer JWT for Swagger UI or API clients."""
    _, token = AuthService(db).authenticate(payload)
    return TokenResponse(access_token=token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    response.delete_cookie(
        key=settings.auth_cookie_name,
        path="/",
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        **({"domain": settings.cookie_domain} if settings.cookie_domain else {}),
    )
