
from datetime import datetime, timezone

from sqlalchemy import select, update

from backend.database.user_models import User
from backend.database.session_models import RefreshSession

from backend.security.passwords import password_service
from backend.services.auth_service import auth_service


class AccountError(Exception):

    pass


class AccountService:

    def get_locked_user(self, db, user_id):

        user = db.execute(

            select(User)
            .where(User.id == user_id)
            .with_for_update()

        ).scalar_one_or_none()

        if not user or not user.is_active:

            raise AccountError(
                "Account unavailable."
            )

        return user

    def verify_password(self, user, password):

        if not password_service.verify_password(
            password,
            user.password_hash
        ):

            raise AccountError(
                "Incorrect current password."
            )

    def update_profile(self, db, user_id, full_name):

        user = self.get_locked_user(
            db,
            user_id
        )

        full_name = full_name.strip()

        if not 2 <= len(full_name) <= 100:

            raise AccountError(
                "Invalid full name."
            )

        user.full_name = full_name

        db.commit()
        db.refresh(user)

        return auth_service.serialize_user(user)

    def revoke_sessions(self, db, user_id):

        result = db.execute(

            update(RefreshSession)

            .where(
                RefreshSession.user_id == user_id,
                RefreshSession.revoked_at.is_(None)
            )

            .values(
                revoked_at=datetime.now(timezone.utc)
            )
        )

        return result.rowcount

    def change_password(
        self,
        db,
        user_id,
        current_password,
        new_password
    ):

        user = self.get_locked_user(
            db,
            user_id
        )

        self.verify_password(
            user,
            current_password
        )

        if password_service.verify_password(
            new_password,
            user.password_hash
        ):

            raise AccountError(
                "New password must differ from the current password."
            )

        user.password_hash = (
            password_service.hash_password(
                new_password
            )
        )

        revoked = self.revoke_sessions(
            db,
            user_id
        )

        db.commit()

        return {

            "status": "password_changed",

            "revoked_sessions": revoked,

            "message": "Password changed. Please sign in again."

        }

    def logout_all(self, db, user_id, password):

        user = self.get_locked_user(
            db,
            user_id
        )

        self.verify_password(
            user,
            password
        )

        revoked = self.revoke_sessions(
            db,
            user_id
        )

        db.commit()

        return {

            "status": "sessions_revoked",

            "revoked_sessions": revoked

        }


account_service = AccountService()
