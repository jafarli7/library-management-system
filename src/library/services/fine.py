from decimal import Decimal

from library.domain import Fine, Loan
from library.errors import InvalidStateError, NotFoundError
from library.ports import Clock, FinePolicy, FineRepository


class FineService:
    def __init__(self, fines: FineRepository, policy: FinePolicy, clock: Clock) -> None:
        self._fines = fines
        self._policy = policy
        self._clock = clock

    def charge(self, loan: Loan, days_overdue: int) -> Fine | None:
        amount = self._policy.calculate(days_overdue)
        if amount <= Decimal("0.00"):
            return None
        fine = Fine(
            fine_id=None,
            loan_id=loan.loan_id,
            amount=amount,
            status="UNPAID",
            created_on=self._clock.today(),
        )
        return self._fines.add(fine)

    def pay(self, fine_id: int) -> Fine:
        fine = self._fines.get(fine_id)
        if fine is None:
            raise NotFoundError(f"Fine not found: {fine_id}")
        if fine.status == "PAID":
            raise InvalidStateError(f"Fine {fine_id} is already paid.")
        fine.mark_paid(self._clock.today())
        self._fines.save(fine)
        return fine

    def unpaid_total(self, member_id: int) -> Decimal:
        unpaid = self._fines.unpaid_for_member(member_id)
        return sum((f.amount for f in unpaid), Decimal("0.00"))
