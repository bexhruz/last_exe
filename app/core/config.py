from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/debt_tracker"
    TEST_DATABASE_URL: str = "sqlite+aiosqlite:///:memory:"
    SECRET_KEY: str = "dev-secret-key"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Currency exchange rates
    EXCHANGE_RATES_UZS_TO_USD: float = 0.000079
    EXCHANGE_RATES_USD_TO_UZS: float = 12650
    EXCHANGE_RATES_EUR_TO_USD: float = 1.08
    EXCHANGE_RATES_USD_TO_EUR: float = 0.93

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
