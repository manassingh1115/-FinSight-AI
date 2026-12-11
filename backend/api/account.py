
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    Request
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database.connection import get_db
from backend.database.user_models import User

from backend.security.dependencies import get_current_user

from backend.security.schemas import UserResponse

from backend.security.account_schemas import (
    ProfileUpdate,
    PasswordChange,
    SessionRevokeRequest
)

from backend.services.auth_service import auth_service

from backend.services.account_service import (
    account_service,
    AccountError
)

from backend.api.auth import (
    COOKIE_NAME,
    COOKIE_SECURE,
    validate_origin
)


logger = logging.getLogger("finsight.security")


router = APIRouter(
    prefix="/api/account",
    tags=["Account Management"]
)


def execute_service(db, function, *args):

    try:

        return function(db, *args)

    except (AccountError, ValueError) as exc:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except SQLAlchemyError as exc:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Account operation failed."
        ) from exc


def clear_session_cookie(response):

    response.delete_cookie(

        key=COOKIE_NAME,

        path="/api/auth",

        httponly=True,

        secure=COOKIE_SECURE,

        samesite="strict"

    )

    response.headers["Cache-Control"] = "no-store"


@router.get(
    "/profile",
    response_model=UserResponse
)
def get_profile(

    response: Response,

    current_user: User = Depends(get_current_user)

):

    response.headers["Cache-Control"] = "no-store"

    return auth_service.serialize_user(
        current_user
    )


@router.patch(
    "/profile",
    response_model=UserResponse
)
def update_profile(

    payload: ProfileUpdate,

    request: Request,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    validate_origin(request)

    return execute_service(

        db,

        account_service.update_profile,

        current_user.id,

        payload.full_name

    )


@router.post("/change-password")
def change_password(

    payload: PasswordChange,

    request: Request,

    response: Response,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    validate_origin(request)

    user_id = current_user.id

    result = execute_service(

        db,

        account_service.change_password,

        user_id,

        payload.current_password,

        payload.new_password

    )

    clear_session_cookie(response)

    logger.info(
        "Password changed: user_id=%s",
        user_id
    )

    return result


@router.post("/logout-all")
def logout_all(

    payload: SessionRevokeRequest,

    request: Request,

    response: Response,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    validate_origin(request)

    user_id = current_user.id

    result = execute_service(

        db,

        account_service.logout_all,

        user_id,

        payload.password

    )

    clear_session_cookie(response)

    logger.info(
        "Refresh sessions revoked: user_id=%s",
        user_id
    )

    return result
