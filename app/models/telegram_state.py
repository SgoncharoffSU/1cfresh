from datetime import datetime
from sqlalchemy import Column, DateTime, Integer
from app.db.database import Base


class TelegramPollState(Base):
    __tablename__ = "telegram_poll_state"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    # Legacy singleton row (tenant_id=1) from the single-bot-for-everyone era — unused
    # by new code, kept only so the old row doesn't violate NOT NULL on upgrade.
    tenant_id   = Column(Integer, nullable=True)
    # One row per firm now that each firm runs its own bot — long-poll offset must
    # never be shared, or firms would race each other's getUpdates cursor.
    firm_id     = Column(Integer, nullable=True, unique=True, index=True)
    last_offset = Column(Integer, nullable=False, default=0)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
