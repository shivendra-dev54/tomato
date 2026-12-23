from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from config.db_connect import get_db
from models.user import User
from services.auth_service import get_user_for_access_token

def get_current_user(
    access_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    if access_token is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    user = get_user_for_access_token(db, access_token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired access cookie")
    return user


def require_role(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role.value not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return dependency
