from datetime import timedelta

from library.domain import Loan
from library.errors import InvalidStateError, NotFoundError, RuleViolationError
from library.ports import (
    Clock,
    CopyRepository,
    LoanRepository,
    MemberRepository,
    Notifier,
    ReservationRepository,
    TitleRepository,
)
from library.rules import Rules
from library.services.fine import FineService


class LoanService:
    def __init__(
        self,
        loans: LoanRepository,
        copies: CopyRepository,
        reservations: ReservationRepository,
        fines: FineService,
        rules: Rules,
        clock: Clock,
        notifier: Notifier,
        members: MemberRepository | None = None,
        titles: TitleRepository | None = None,
    ) -> None:
        self._loans = loans
        self._copies = copies
        self._reservations = reservations
        self._fines = fines
        self._rules = rules
        self._clock = clock
        self._notifier = notifier
        self._members = members
        self._titles = titles

    def borrow(self, member_id: int, barcode: str) -> Loan:
        if self._members is not None:
            member = self._members.get(member_id)
            if member is None:
                raise NotFoundError(f"Member not found: {member_id}")
            if member.status != "ACTIVE":
                raise InvalidStateError(f"Member {member_id} is not ACTIVE.")

        copy = self._copies.get_by_barcode(barcode.strip())
        if copy is None:
            raise NotFoundError(f"Copy not found: {barcode}")

        ready_res = None
        if copy.status == "AVAILABLE":
            pass
        elif copy.status == "HELD":
            ready_res = self._reservations.find_ready_for_member_and_title(member_id, copy.title_id)
            if ready_res is None or ready_res.held_copy_id != copy.copy_id:
                raise RuleViolationError("FR-04", f"Copy {barcode} is held for another member.")
        else:
            raise RuleViolationError("FR-04", f"Copy {barcode} is not available (status={copy.status}).")

        if self._loans.count_active(member_id) >= self._rules.max_loans:
            raise RuleViolationError(
                "BR-02",
                f"Member {member_id} already has {self._rules.max_loans} active loans.",
            )

        unpaid = self._fines.unpaid_total(member_id)
        if unpaid >= self._rules.fine_block_limit:
            raise RuleViolationError(
                "BR-06",
                f"Unpaid fines ({unpaid}) reach or exceed limit ({self._rules.fine_block_limit}).",
            )

        today = self._clock.today()
        due_date = today + timedelta(days=self._rules.loan_days)
        loan = self._loans.add(
            Loan(
                loan_id=None,
                member_id=member_id,
                copy_id=copy.copy_id,
                loan_date=today,
                due_date=due_date,
                return_date=None,
                renewal_count=0,
                status="ACTIVE",
            )
        )
        copy.status = "ON_LOAN"
        self._copies.save(copy)

        if ready_res is not None:
            ready_res.status = "FULFILLED"
            self._reservations.save(ready_res)

        return loan

    def return_copy(self, barcode: str) -> Loan:
        copy = self._copies.get_by_barcode(barcode.strip())
        if copy is None:
            raise NotFoundError(f"Copy not found: {barcode}")

        loan = self._loans.find_active_by_copy(copy.copy_id)
        if loan is None:
            raise InvalidStateError(f"No active loan for copy {barcode}.")

        today = self._clock.today()
        loan.return_date = today
        loan.status = "RETURNED"
        self._loans.save(loan)

        overdue_days = loan.days_overdue(today)
        if overdue_days > 0:
            self._fines.charge(loan, overdue_days)

        next_res = self._reservations.first_waiting(copy.title_id)
        if next_res is not None:
            next_res.mark_ready(copy.copy_id)
            self._reservations.save(next_res)
            copy.status = "HELD"
            self._copies.save(copy)

            title = self._titles.get(copy.title_id) if self._titles is not None else None
            title_name = title.name if title is not None else f"Title #{copy.title_id}"
            self._notifier.hold_ready(next_res.member_id, title_name)
        else:
            copy.status = "AVAILABLE"
            self._copies.save(copy)

        return loan

    def renew(self, member_id: int, loan_id: int) -> Loan:
        loan = self._loans.get(loan_id)
        if loan is None:
            raise NotFoundError(f"Loan not found: {loan_id}")
        if loan.member_id != member_id:
            raise RuleViolationError("FR-06", "Cannot renew another member's loan.")
        if loan.status != "ACTIVE":
            raise InvalidStateError("Only active loans can be renewed.")
        if loan.renewal_count >= self._rules.max_renewals:
            raise RuleViolationError(
                "BR-03",
                f"Maximum renewals ({self._rules.max_renewals}) reached.",
            )

        today = self._clock.today()
        if loan.is_overdue(today):
            raise RuleViolationError("BR-04", "Cannot renew an overdue loan.")

        copy = self._copies.get(loan.copy_id)
        if copy is not None and self._reservations.active_for_title(copy.title_id):
            raise RuleViolationError("BR-04", "Cannot renew a title with an active reservation.")

        loan.extend(self._rules.renewal_days)
        self._loans.save(loan)
        return loan

    def list_active_loans(self, member_id: int) -> list[Loan]:
        return self._loans.list_active_by_member(member_id)
