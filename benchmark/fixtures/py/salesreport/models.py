from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Sale:
    sold_on: date
    region: str
    product: str
    units: int
    unit_price: Decimal

    @property
    def total(self) -> Decimal:
        return self.unit_price * self.units
