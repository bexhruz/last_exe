from datetime import datetime
from typing import Optional, List
from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, field_validator

from app.schemas.person import PersonCreate, PersonResponse


class DebtCreate(BaseModel):
    person: Optional[PersonCreate] = None
    person_id: Optional[UUID] = None
    debt_type: str
    amount: Decimal
    currency: str
    description: Optional[str] = None
    borrowed_at: datetime
    due_at: datetime
    reminder_at: Optional[datetime] = None

    @field_validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        return v

    @field_validator('debt_type')
    def validate_debt_type(cls, v):
        if v not in ['owed_to', 'owed_by']:
            raise ValueError('debt_type must be either owed_to or owed_by')
        return v


class DebtUpdate(BaseModel):
    person_id: Optional[UUID] = None
    debt_type: Optional[str] = None
    amount: Optional[Decimal] = None
    currency: Optional[str] = None
    description: Optional[str] = None
    borrowed_at: Optional[datetime] = None
    due_at: Optional[datetime] = None
    reminder_at: Optional[datetime] = None
    returned: Optional[bool] = None

    @field_validator('amount')
    def validate_amount(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Amount must be greater than 0')
        return v

    @field_validator('debt_type')
    def validate_debt_type(cls, v):
        if v is not None and v not in ['owed_to', 'owed_by']:
            raise ValueError('debt_type must be either owed_to or owed_by')
        return v


class DebtResponse(BaseModel):
    id: UUID
    user_id: UUID
    person_id: UUID
    person: PersonResponse
    debt_type: str
    amount: str
    currency: str
    description: Optional[str]
    created_at: datetime
    borrowed_at: datetime
    due_at: datetime
    returned: bool
    returned_at: Optional[datetime]
    reminder_at: Optional[datetime]
    reminded_at: Optional[datetime]

    class Config:
        from_attributes = True


class DebtListResponse(BaseModel):
    items: List[DebtResponse]
    total: int
    limit: int
    offset: int


class PersonDebtsGroup(BaseModel):
    person: PersonResponse
    total_owed_to: str
    total_owed_by: str
    debts: List[DebtResponse]


class DebtGroupedResponse(BaseModel):
    grouped_by_person: List[PersonDebtsGroup]
