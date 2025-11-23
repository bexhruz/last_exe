import uuid
from datetime import datetime
import enum

from sqlalchemy import Column, String, Numeric, Boolean, DateTime, ForeignKey, Enum, Text
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class DebtType(enum.Enum):
    owed_to = "owed_to"
    owed_by = "owed_by"


class Debt(Base):
    __tablename__ = "debts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    person_id = Column(UUID(as_uuid=True), ForeignKey("persons.id", ondelete="CASCADE"), nullable=False, index=True)
    debt_type = Column(Enum(DebtType), nullable=False, index=True)
    amount = Column(Numeric(precision=20, scale=2), nullable=False)
    currency = Column(String, ForeignKey("currencies.code"), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    borrowed_at = Column(DateTime, nullable=False)
    due_at = Column(DateTime, nullable=False, index=True)
    returned = Column(Boolean, default=False, nullable=False, index=True)
    returned_at = Column(DateTime, nullable=True)
    reminder_at = Column(DateTime, nullable=True, index=True)
    reminded_at = Column(DateTime, nullable=True)
