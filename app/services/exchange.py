import os
from decimal import Decimal
from typing import Dict


class ExchangeRateService:
    def __init__(self):
        self.rates: Dict[str, Dict[str, Decimal]] = self._load_rates_from_env()
    
    def _load_rates_from_env(self) -> Dict[str, Dict[str, Decimal]]:
        rates = {}
        
        for key, value in os.environ.items():
            if key.startswith("EXCHANGE_RATES_"):
                parts = key.replace("EXCHANGE_RATES_", "").split("_TO_")
                if len(parts) == 2:
                    from_currency, to_currency = parts
                    if from_currency not in rates:
                        rates[from_currency] = {}
                    rates[from_currency][to_currency] = Decimal(value)
        
        return rates
    
    def get_rate(self, from_code: str, to_code: str) -> Decimal:
        if from_code == to_code:
            return Decimal("1")
        
        if from_code in self.rates and to_code in self.rates[from_code]:
            return self.rates[from_code][to_code]
        
        return Decimal("1")
    
    def convert(self, amount: Decimal, from_code: str, to_code: str) -> Decimal:
        rate = self.get_rate(from_code, to_code)
        return amount * rate


exchange_service = ExchangeRateService()
