from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.life_repository import LifeRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.life_repo = LifeRepository(db)

    def register(self, payload: RegisterRequest) -> tuple[User, str]:
        existing = self.repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        try:
            user = self.repo.create_user_with_preferences(
                full_name=payload.full_name,
                email=payload.email,
                hashed_password=hash_password(payload.password),
                timezone=payload.timezone,
                commit=False,
            )
            self.life_repo.seed_default_life_areas(user.id, commit=False)
            self.db.commit()
            self.db.refresh(user)
        except IntegrityError as exc:
            self.db.rollback()
            if self.repo.get_by_email(payload.email) is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists.",
                ) from exc
            raise
        token = create_access_token(user.id)
        return user, token

    def authenticate(self, payload: LoginRequest) -> tuple[User, str]:
        user = self.repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is inactive.",
            )
        token = create_access_token(user.id)
        return user, token
