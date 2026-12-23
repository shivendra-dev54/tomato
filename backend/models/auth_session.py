from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func

from config.db_connect import Base


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    refresh_expires_at = Column(DateTime(timezone=True), nullable=False)
    refresh_token_id = Column(String(36), nullable=False)
    revoked_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
