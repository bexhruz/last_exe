from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.settings import Settings
from app.models.currency import Currency
from app.schemas.settings import SettingsResponse, SettingsUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/", response_model=SettingsResponse)
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Settings).filter(Settings.user_id == current_user.id)
    )
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = Settings(
            user_id=current_user.id,
            base_currency="UZS",
            reminder_default_minutes_before_due=None,
            created_at=datetime.utcnow()
        )
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    
    return settings


@router.patch("/", response_model=SettingsResponse)
async def update_settings(
    settings_data: SettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if settings_data.base_currency:
        result = await db.execute(
            select(Currency).filter(Currency.code == settings_data.base_currency)
        )
        currency = result.scalar_one_or_none()
        if not currency:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid currency code"
            )
    
    result = await db.execute(
        select(Settings).filter(Settings.user_id == current_user.id)
    )
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = Settings(
            user_id=current_user.id,
            base_currency=settings_data.base_currency or "UZS",
            reminder_default_minutes_before_due=settings_data.reminder_default_minutes_before_due,
            created_at=datetime.utcnow()
        )
        db.add(settings)
    else:
        if settings_data.base_currency is not None:
            settings.base_currency = settings_data.base_currency
        if settings_data.reminder_default_minutes_before_due is not None:
            settings.reminder_default_minutes_before_due = settings_data.reminder_default_minutes_before_due
    
    await db.commit()
    await db.refresh(settings)
    
    return settings
