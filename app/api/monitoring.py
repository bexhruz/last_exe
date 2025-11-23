from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.settings import Settings
from app.models.debt import Debt, DebtType
from app.schemas.monitoring import MonitoringResponse
from app.services.exchange import exchange_service

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])


@router.get("/", response_model=MonitoringResponse)
async def get_monitoring(
    base_currency: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if not base_currency:
        result = await db.execute(
            select(Settings).filter(Settings.user_id == current_user.id)
        )
        settings = result.scalar_one_or_none()
        base_currency = settings.base_currency if settings else "UZS"
    
    result = await db.execute(
        select(Debt).filter(
            Debt.user_id == current_user.id,
            Debt.returned == False
        )
    )
    debts = result.scalars().all()
    
    total_owed_to = Decimal("0")
    total_owed_by = Decimal("0")
    
    for debt in debts:
        converted_amount = exchange_service.convert(
            Decimal(str(debt.amount)),
            debt.currency,
            base_currency
        )
        
        if debt.debt_type == DebtType.owed_to:
            total_owed_to += converted_amount
        elif debt.debt_type == DebtType.owed_by:
            total_owed_by += converted_amount
    
    balance = total_owed_to - total_owed_by
    
    return MonitoringResponse(
        total_owed_to=f"{total_owed_to:.2f}",
        total_owed_by=f"{total_owed_by:.2f}",
        balance=f"{balance:.2f}",
        currency=base_currency
    )
