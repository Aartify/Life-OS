from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User, UserPreferences
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserPreferencesUpdate, UserUpdate


class UserService:
    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def update_profile(self, user: User, payload: UserUpdate) -> User:
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return user

        if "email" in updates and updates["email"] != user.email:
            existing = self.repo.get_by_email(updates["email"])
            if existing is not None and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists.",
                )

        return self.repo.update_user(user, **updates)

    def delete_account(self, user: User) -> None:
        self.repo.delete_user(user)

    def get_preferences(self, user: User) -> UserPreferences:
        prefs = self.repo.get_preferences(user.id)
        if prefs is None:
            prefs = self.repo.create_default_preferences(user.id)
        return prefs

    def update_preferences(
        self,
        user: User,
        payload: UserPreferencesUpdate,
    ) -> UserPreferences:
        prefs = self.get_preferences(user)
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return prefs

        if "unavailable_windows" in updates and updates["unavailable_windows"] is not None:
            updates["unavailable_windows"] = [
                window.model_dump() if hasattr(window, "model_dump") else window
                for window in payload.unavailable_windows or []
            ]

        return self.repo.update_preferences(prefs, **updates)
