import base64
import hashlib
import hmac
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.auth_session import AuthSession
from models.customer import Customer
from models.enums import UserRole
from models.rider import Rider
from models.user import User
from schemas.api_schema import Role, SigninRequest, SignupRequest

_TOKEN_SECRET = os.getenv("TOKEN_SECRET") or secrets.token_urlsafe(32)
ACCESS_TOKEN_MINUTES = 15
REFRESH_TOKEN_DAYS = 30


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _encode_token(claims: dict) -> str:
    payload = _b64encode(json.dumps(claims, separators=(",", ":")).encode())
    signature = hmac.new(_TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).digest()
    return f"{payload}.{_b64encode(signature)}"


def _decode_token(token: str) -> dict | None:
    try:
        payload, signature = token.split(".", 1)
        expected = hmac.new(_TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64decode(signature)):
            return None
        claims = json.loads(_b64decode(payload))
        if int(claims["exp"]) <= int(datetime.now(timezone.utc).timestamp()):
            return None
        return claims
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"pbkdf2_sha256${_b64encode(salt)}${_b64encode(derived)}"


def _verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        derived = hashlib.pbkdf2_hmac("sha256", password.encode(), _b64decode(salt), 310_000)
        return hmac.compare_digest(derived, _b64decode(expected))
    except (ValueError, TypeError):
        return False


def user_data(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role.value,
        "is_active": user.is_active,
    }


def _issue_tokens(db: Session, user: User, session: AuthSession | None = None) -> dict:
    now = datetime.now(timezone.utc)
    refresh_token_id = str(uuid.uuid4())
    if session is None:
        session = AuthSession(
            id=str(uuid.uuid4()),
            user_id=user.id,
            refresh_expires_at=now + timedelta(days=REFRESH_TOKEN_DAYS),
            refresh_token_id=refresh_token_id,
        )
        db.add(session)
    else:
        session.refresh_token_id = refresh_token_id
        session.refresh_expires_at = now + timedelta(days=REFRESH_TOKEN_DAYS)
    access = _encode_token({
        "sub": user.id,
        "role": user.role.value,
        "sid": session.id,
        "typ": "access",
        "jti": str(uuid.uuid4()),
        "exp": int((now + timedelta(minutes=ACCESS_TOKEN_MINUTES)).timestamp()),
    })
    refresh = _encode_token({
        "sub": user.id,
        "sid": session.id,
        "typ": "refresh",
        "jti": refresh_token_id,
        "exp": int((now + timedelta(days=REFRESH_TOKEN_DAYS)).timestamp()),
    })
    db.commit()
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_MINUTES * 60,
        "user": user_data(user),
    }


def create_user(db: Session, payload: SignupRequest) -> User:
    user = User(
        name=payload.name,
        email=payload.email.strip().lower(),
        phone=payload.phone,
        password_hash=_hash_password(payload.password),
        role=UserRole(payload.role.value),
    )
    db.add(user)
    try:
        db.flush()
        if payload.role == Role.CUSTOMER:
            db.add(Customer(user_id=user.id))
        elif payload.role == Role.RIDER:
            db.add(Rider(user_id=user.id))
        db.flush()
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email or phone is already registered") from exc


def signup(db: Session, payload: SignupRequest) -> dict:
    return _issue_tokens(db, create_user(db, payload))


def signin(db: Session, payload: SigninRequest) -> dict:
    user = db.scalar(select(User).where(User.email == payload.email.strip().lower()))
    if user is None or not _verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    return _issue_tokens(db, user)


def refresh_tokens(db: Session, refresh_token: str) -> dict:
    claims = _decode_token(refresh_token)
    if claims is None or claims.get("typ") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    session = db.get(AuthSession, claims.get("sid"))
    user = db.get(User, claims.get("sub"))
    if (
        session is None
        or session.revoked_at is not None
        or session.user_id != claims.get("sub")
        or session.refresh_token_id != claims.get("jti")
        or user is None
    ):
        raise HTTPException(status_code=401, detail="Invalid or revoked refresh token")
    if session.refresh_expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    return _issue_tokens(db, user, session)


def get_user_for_access_token(db: Session, token: str) -> User | None:
    claims = _decode_token(token)
    if claims is None or claims.get("typ") != "access":
        return None
    session = db.get(AuthSession, claims.get("sid"))
    if (
        session is None
        or session.revoked_at is not None
        or session.user_id != claims.get("sub")
    ):
        return None
    user = db.get(User, claims.get("sub"))
    return user if user is not None and user.is_active else None


def logout(db: Session, user: User, access_token: str) -> None:
    claims = _decode_token(access_token)
    session = db.get(AuthSession, claims.get("sid")) if claims is not None else None
    if (
        claims is None
        or claims.get("typ") != "access"
        or claims.get("sub") != user.id
        or session is None
        or session.user_id != user.id
    ):
        raise HTTPException(status_code=401, detail="Invalid access token")
    session.revoked_at = datetime.now(timezone.utc)
    db.commit()
