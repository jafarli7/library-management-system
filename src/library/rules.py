from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Rules:
    loan_days: int = 14
    max_loans: int = 5
    max_renewals: int = 2
    renewal_days: int = 14
    fine_per_day: Decimal = Decimal("0.50")
    fine_block_limit: Decimal = Decimal("5.00")
    max_fine: Decimal = Decimal("10.00")
