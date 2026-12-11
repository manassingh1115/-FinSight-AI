from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database.connection import get_db
from backend.security.dependencies import get_current_user
from backend.database.user_models import User

def get_owned_db(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.info['owner_id'] = user.id
    try:
        yield db
    finally:
        db.info.pop('owner_id', None)

def owner_id(db: Session) -> int:
    value = db.info.get('owner_id')
    if not isinstance(value, int) or value <= 0:
        raise HTTPException(status_code=401, detail='Authentication required')
    return value
