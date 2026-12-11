
from fastapi import (
    Depends,
    HTTPException,
    status
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.user_models import User

from backend.security.tokens import (
    token_service,
    TokenError
)


bearer_scheme = HTTPBearer(
    auto_error=False
)


def unauthorized():

    return HTTPException(

        status_code=status.HTTP_401_UNAUTHORIZED,

        detail="Invalid or expired authentication.",

        headers={
            "WWW-Authenticate": "Bearer"
        }

    )


def get_current_user(

    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),

    db: Session = Depends(get_db)

):

    if credentials is None:

        raise unauthorized()

    try:

        user_id = token_service.get_user_id(
            credentials.credentials
        )

    except TokenError:

        raise unauthorized()

    user = db.get(
        User,
        user_id
    )

    if not user or not user.is_active:

        raise unauthorized()

    return user
