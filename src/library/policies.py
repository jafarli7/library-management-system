from decimal import Decimal


class FlatRateFinePolicy:
    def __init__(self, rate: Decimal = Decimal("0.50")) -> None:
        self._rate = rate

    def calculate(self, days_overdue: int) -> Decimal:
        if days_overdue <= 0:
            return Decimal("0.00")
        return (self._rate * days_overdue).quantize(Decimal("0.01"))


class CappedFinePolicy:
    def __init__(self, rate: Decimal = Decimal("0.50"), cap: Decimal = Decimal("10.00")) -> None:
        self._rate = rate
        self._cap = cap

    def calculate(self, days_overdue: int) -> Decimal:
        if days_overdue <= 0:
            return Decimal("0.00")
        raw = (self._rate * days_overdue).quantize(Decimal("0.01"))
        return min(raw, self._cap)
