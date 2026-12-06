from decimal import Decimal


class FlatRateFinePolicy:
    def __init__(self, rate: Decimal = Decimal("0.50")) -> None:
        self._rate = rate

    def calculate(self, days_overdue: int) -> Decimal:
        if days_overdue <= 0:
            return Decimal("0.00")
        return (self._rate * days_overdue).quantize(Decimal("0.01"))
