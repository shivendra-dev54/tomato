from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user
from controllers import auth
from models.user import User
from schemas.api_schema import SigninRequest, SignupRequest

auth_router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@auth_router.post("/signup")
def signup(
	payload: SignupRequest,
	response: Response,
	db: Session = Depends(get_db),
):
	return auth.signup(db, payload, response)


@auth_router.post("/signin")
def signin(
	payload: SigninRequest,
	response: Response,
	db: Session = Depends(get_db),
):
	return auth.signin(db, payload, response)


@auth_router.post("/refresh")
def refresh(
	response: Response,
	refresh_token: str | None = Cookie(default=None),
	db: Session = Depends(get_db),
):
	if refresh_token is None:
		raise HTTPException(status_code=401, detail="Refresh cookie is required")
	return auth.refresh(db, refresh_token, response)


@auth_router.post("/logout")
def logout(
	response: Response,
	user: User = Depends(get_current_user),
	access_token: str = Cookie(),
	db: Session = Depends(get_db),
):
	return auth.logout(db, user, access_token, response)


@auth_router.get("/me")
def me(user: User = Depends(get_current_user)):
	return auth.me(user)
