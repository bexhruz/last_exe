from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID


class NotificationSender(ABC):
    @abstractmethod
    async def send_reminder(self, user_id: UUID, debt_id: UUID, message: str) -> None:
        pass


class LogNotificationSender(NotificationSender):
    async def send_reminder(self, user_id: UUID, debt_id: UUID, message: str) -> None:
        print(f"[REMINDER] User: {user_id}, Debt: {debt_id}, Message: {message}")


notification_sender = LogNotificationSender()
