import os

from fastapi import Response
from sqlalchemy.orm import Session

from models.user import User
from schemas.api_schema import (
	SigninRequest,
	SignupRequest,
)
from services import auth_service
from services.auth_service import ACCESS_TOKEN_MINUTES, REFRESH_TOKEN_DAYS
from controllers.utils.success import _success


def _set_auth_cookies(response: Response, tokens: dict) -> None:
	secure = os.getenv("COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}
	response.set_cookie(
		"access_token",
		tokens["access_token"],
		max_age=ACCESS_TOKEN_MINUTES * 60,
		path="/",
		httponly=True,
		secure=secure,
		samesite="lax",
	)
	response.set_cookie(
		"refresh_token",
		tokens["refresh_token"],
		max_age=REFRESH_TOKEN_DAYS * 24 * 60 * 60,
		path="/api/auth",
		httponly=True,
		secure=secure,
		samesite="lax",
	)


def _clear_auth_cookies(response: Response) -> None:
	secure = os.getenv("COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}
	response.delete_cookie(
		"access_token", path="/", httponly=True, secure=secure, samesite="lax"
	)
	response.delete_cookie(
		"refresh_token", path="/api/auth", httponly=True, secure=secure, samesite="lax"
	)


def signup(db: Session, payload: SignupRequest, response: Response):
	tokens = auth_service.signup(db, payload)
	_set_auth_cookies(response, tokens)
	return _success(tokens["user"], "Account created")


def signin(db: Session, payload: SigninRequest, response: Response):
	tokens = auth_service.signin(db, payload)
	_set_auth_cookies(response, tokens)
	return _success(tokens["user"], "Signed in")


def refresh(db: Session, token: str, response: Response):
	tokens = auth_service.refresh_tokens(db, token)
	_set_auth_cookies(response, tokens)
	return _success(tokens["user"], "Token refreshed")


def logout(db: Session, user: User, access_token: str, response: Response):
	auth_service.logout(db, user, access_token)
	_clear_auth_cookies(response)
	return _success(None, "Signed out")


def me(user: User):
	return _success(auth_service.user_data(user))
