from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class SettingsUpdate(BaseModel):
    base_currency: Optional[str] = None
    reminder_default_minutes_before_due: Optional[int] = None


class SettingsResponse(BaseModel):
    id: UUID
    user_id: UUID
    base_currency: str
    reminder_default_minutes_before_due: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True
