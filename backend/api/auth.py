
import os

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

from backend.security.schemas import (
    RegisterRequest,
    LoginRequest,
    UserResponse
)

from backend.security.dependencies import get_current_user

from backend.services.auth_service import (
    auth_service,
    AuthenticationError,
    AccountConflict
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

COOKIE_NAME = "finsight_refresh"

COOKIE_SECURE = (
    os.getenv("COOKIE_SECURE", "false").lower()
    == "true"
)

ALLOWED_ORIGINS = {
    origin.strip()
    for origin in os.getenv(
        "AUTH_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
}


def validate_origin(request: Request):

    if request.headers.get("origin") not in ALLOWED_ORIGINS:

        raise HTTPException(
            status_code=403,
            detail="Untrusted request origin."
        )


def execute_service(db, function, *args):

    try:

        return function(db, *args)

    except AccountConflict as exc:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except AuthenticationError as exc:

        db.rollback()

        raise HTTPException(
            status_code=401,
            detail=str(exc)
        ) from exc

    except ValueError as exc:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except SQLAlchemyError as exc:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Authentication database error."
        ) from exc


def browser_session(response, result):

    refresh_token = result.pop("refresh_token")

    response.set_cookie(
        key=COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        max_age=7 * 24 * 60 * 60,
        path="/api/auth"
    )

    response.headers["Cache-Control"] = "no-store"

    return result


@router.get("/health")
def authentication_health():

    return {
        "status": "available",
        "authentication": "JWT",
        "password_hashing": "Argon2id",
        "refresh_rotation": True,
        "browser_cookie": True
    }


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    validate_origin(request)

    return execute_service(
        db,
        auth_service.register,
        payload.full_name,
        payload.email,
        payload.password
    )


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    validate_origin(request)

    result = execute_service(
        db,
        auth_service.login,
        payload.email,
        payload.password
    )

    return browser_session(response, result)


@router.post("/refresh")
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    validate_origin(request)

    token = request.cookies.get(COOKIE_NAME)

    if not token or len(token) > 512:

        raise HTTPException(
            status_code=401,
            detail="Refresh session unavailable."
        )

    result = execute_service(
        db,
        auth_service.refresh,
        token
    )

    return browser_session(response, result)


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    validate_origin(request)

    token = request.cookies.get(COOKIE_NAME)

    if token and len(token) <= 512:

        execute_service(
            db,
            auth_service.logout,
            token
        )

    response.delete_cookie(
        key=COOKIE_NAME,
        path="/api/auth",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict"
    )

    response.headers["Cache-Control"] = "no-store"

    return {"status": "logged_out"}


@router.get(
    "/me",
    response_model=UserResponse
)
def get_profile(
    response: Response,
    current_user: User = Depends(get_current_user)
):

    response.headers["Cache-Control"] = "no-store"

    return auth_service.serialize_user(current_user)
