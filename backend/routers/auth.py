from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user
from controllers import api_controller
from models.user import User
from schemas.api_schema import SigninRequest, SignupRequest

auth_router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@auth_router.post("/signup")
def signup(
    payload: SignupRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    return api_controller.signup(db, payload, response)


@auth_router.post("/signin")
def signin(
    payload: SigninRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    return api_controller.signin(db, payload, response)


@auth_router.post("/refresh")
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if refresh_token is None:
        raise HTTPException(status_code=401, detail="Refresh cookie is required")
    return api_controller.refresh(db, refresh_token, response)


@auth_router.post("/logout")
def logout(
    response: Response,
    user: User = Depends(get_current_user),
    access_token: str = Cookie(),
    db: Session = Depends(get_db),
):
    return api_controller.logout(db, user, access_token, response)


@auth_router.get("/me")
def me(user: User = Depends(get_current_user)):
    return api_controller.me(user)
