from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, UserPreferences


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID) -> User | None:
        stmt = select(User).where(User.id == user_id)
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.strip().lower())
        return self.db.scalar(stmt)

    def create_user_with_preferences(
        self,
        *,
        full_name: str,
        email: str,
        hashed_password: str,
        timezone: str = "UTC",
        commit: bool = True,
    ) -> User:
        user = User(
            full_name=full_name.strip(),
            email=email.strip().lower(),
            hashed_password=hashed_password,
            preferences=UserPreferences(timezone=timezone or "UTC"),
        )
        self.db.add(user)
        if commit:
            self.db.commit()
            self.db.refresh(user)
        else:
            self.db.flush()
        return user

    def update_user(self, user: User, **fields: object) -> User:
        for key, value in fields.items():
            setattr(user, key, value)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete_user(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()

    def get_preferences(self, user_id: UUID) -> UserPreferences | None:
        stmt = select(UserPreferences).where(UserPreferences.user_id == user_id)
        return self.db.scalar(stmt)

    def create_default_preferences(self, user_id: UUID) -> UserPreferences:
        prefs = UserPreferences(user_id=user_id)
        self.db.add(prefs)
        self.db.commit()
        self.db.refresh(prefs)
        return prefs

    def update_preferences(
        self,
        preferences: UserPreferences,
        **fields: object,
    ) -> UserPreferences:
        for key, value in fields.items():
            setattr(preferences, key, value)
        self.db.add(preferences)
        self.db.commit()
        self.db.refresh(preferences)
        return preferences
