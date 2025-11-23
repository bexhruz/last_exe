from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.models.debt import Debt
from app.services.notification import notification_sender


scheduler = AsyncIOScheduler()


async def check_reminders():
    async with AsyncSessionLocal() as db:
        now = datetime.utcnow()
        
        result = await db.execute(
            select(Debt).filter(
                Debt.reminder_at <= now,
                Debt.reminded_at.is_(None),
                Debt.returned == False
            )
        )
        debts_to_remind = result.scalars().all()
        
        for debt in debts_to_remind:
            message = f"Reminder: Debt of {debt.amount} {debt.currency} is due on {debt.due_at}"
            await notification_sender.send_reminder(
                user_id=debt.user_id,
                debt_id=debt.id,
                message=message
            )
            debt.reminded_at = now
        
        if debts_to_remind:
            await db.commit()


def start_scheduler():
    scheduler.add_job(check_reminders, 'interval', minutes=5)
    scheduler.start()


def stop_scheduler():
    scheduler.shutdown()
