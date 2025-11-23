from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class PersonBase(BaseModel):
    full_name: str
    phone: Optional[str] = None
    note: Optional[str] = None


class PersonCreate(PersonBase):
    pass


class PersonResponse(BaseModel):
    id: UUID
    full_name: str
    phone: Optional[str]
    note: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
