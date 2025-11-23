from pydantic import BaseModel


class MonitoringResponse(BaseModel):
    total_owed_to: str
    total_owed_by: str
    balance: str
    currency: str
