from sqlalchemy import Column, String, Numeric

from app.core.database import Base


class Currency(Base):
    __tablename__ = "currencies"

    code = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    symbol = Column(String, nullable=True)
    rate_to_base = Column(Numeric(precision=20, scale=10), nullable=True)
