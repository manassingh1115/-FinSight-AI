
import hashlib
import secrets

from datetime import (
    datetime,
    timedelta,
    timezone
)

from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from backend.database.user_models import User
from backend.database.session_models import RefreshSession

from backend.security.passwords import password_service
from backend.security.tokens import token_service
from backend.security.config import security_config


class AuthenticationError(Exception):

    pass


class AccountConflict(Exception):

    pass


class AuthService:

    REFRESH_TOKEN_DAYS = 7

    def __init__(self):

        self.dummy_hash = password_service.hash_password(
            secrets.token_urlsafe(32)
        )

    @staticmethod
    def normalize_email(email):

        return str(email).strip().lower()

    @staticmethod
    def hash_token(token):

        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def utc_now():

        return datetime.now(timezone.utc)

    def serialize_user(self, user):

        return {

            "id": user.id,

            "full_name": user.full_name,

            "email": user.email,

            "is_active": user.is_active,

            "created_at": user.created_at,

            "last_login": user.last_login

        }

    def register(
        self,
        db,
        full_name,
        email,
        password
    ):

        email = self.normalize_email(email)

        existing = db.execute(

            select(User).where(
                User.email == email
            )

        ).scalar_one_or_none()

        if existing:

            raise AccountConflict(
                "Unable to register this account."
            )

        password_hash = password_service.hash_password(
            password
        )

        user = User(

            full_name=full_name.strip(),

            email=email,

            password_hash=password_hash,

            is_active=True

        )

        db.add(user)

        try:

            db.commit()

        except IntegrityError as exc:

            db.rollback()

            raise AccountConflict(
                "Unable to register this account."
            ) from exc

        db.refresh(user)

        return self.serialize_user(user)

    def create_session(
        self,
        db,
        user,
        family_id=None,
        expires_at=None
    ):

        refresh_token = secrets.token_urlsafe(64)

        now = self.utc_now()

        session = RefreshSession(

            user_id=user.id,

            token_hash=self.hash_token(
                refresh_token
            ),

            family_id=family_id or str(uuid4()),

            expires_at=expires_at or (
                now + timedelta(
                    days=self.REFRESH_TOKEN_DAYS
                )
            )

        )

        db.add(session)

        access_token = token_service.create_access_token(
            user.id
        )

        db.flush()

        return {

            "access_token": access_token,

            "refresh_token": refresh_token,

            "token_type": "bearer",

            "expires_in": (
                security_config.ACCESS_TOKEN_EXPIRE_MINUTES
                * 60
            ),

            "user": self.serialize_user(user)

        }

    def login(self, db, email, password):

        email = self.normalize_email(email)

        user = db.execute(

            select(User).where(
                User.email == email
            )

        ).scalar_one_or_none()

        stored_hash = (
            user.password_hash
            if user
            else self.dummy_hash
        )

        valid, updated_hash = (
            password_service.verify_and_update(
                password,
                stored_hash
            )
        )

        if not user or not valid or not user.is_active:

            raise AuthenticationError(
                "Invalid email or password."
            )

        if updated_hash:

            user.password_hash = updated_hash

        user.last_login = self.utc_now()

        result = self.create_session(
            db,
            user
        )

        db.commit()

        return result

    def revoke_family(self, db, family_id):

        db.execute(

            update(RefreshSession)

            .where(
                RefreshSession.family_id == family_id,
                RefreshSession.revoked_at.is_(None)
            )

            .values(
                revoked_at=self.utc_now()
            )

        )

    def refresh(self, db, refresh_token):

        token_hash = self.hash_token(
            refresh_token
        )

        session = db.execute(

            select(RefreshSession)

            .where(
                RefreshSession.token_hash == token_hash
            )

            .with_for_update()

        ).scalar_one_or_none()

        if not session:

            raise AuthenticationError(
                "Invalid refresh token."
            )

        now = self.utc_now()

        if session.revoked_at is not None:

            self.revoke_family(
                db,
                session.family_id
            )

            db.commit()

            raise AuthenticationError(
                "Refresh token reuse detected. Login again."
            )

        if session.expires_at <= now:

            session.revoked_at = now

            db.commit()

            raise AuthenticationError(
                "Refresh token expired."
            )

        user = db.get(
            User,
            session.user_id
        )

        if not user or not user.is_active:

            self.revoke_family(
                db,
                session.family_id
            )

            db.commit()

            raise AuthenticationError(
                "Account unavailable."
            )

        session.revoked_at = now

        result = self.create_session(

            db,

            user,

            family_id=session.family_id,

            expires_at=session.expires_at

        )

        db.commit()

        return result

    def logout(self, db, refresh_token):

        session = db.execute(

            select(RefreshSession)

            .where(
                RefreshSession.token_hash
                == self.hash_token(refresh_token)
            )

            .with_for_update()

        ).scalar_one_or_none()

        if session:

            self.revoke_family(
                db,
                session.family_id
            )

            db.commit()

        return {
            "status": "logged_out"
        }


auth_service = AuthService()
