from datetime import date, timedelta
from decimal import Decimal
import pytest

from library.infra.sqlite import SqliteRepositories
from library.policies import CappedFinePolicy
from library.rules import Rules
from library.services.catalog import CatalogService
from library.services.fine import FineService
from library.services.loan import LoanService
from library.services.member import MemberService


class MutableClock:
    def __init__(self, current: date) -> None:
        self.current = current

    def today(self) -> date:
        return self.current


class DummyNotifier:
    def hold_ready(self, member_id: int, title_name: str) -> None:
        pass


@pytest.mark.parametrize(
    "days_overdue,expected",
    [
        (0, Decimal("0.00")),
        (19, Decimal("9.50")),
        (20, Decimal("10.00")),
        (21, Decimal("10.00")),
        (50, Decimal("10.00")),
    ],
)
def test_capped_fine_policy_boundaries(days_overdue, expected):
    policy = CappedFinePolicy(Decimal("0.50"), Decimal("10.00"))
    assert policy.calculate(days_overdue) == expected


def test_loan_return_applies_fine_cap():
    repos = SqliteRepositories(":memory:")
    clock = MutableClock(date(2026, 11, 1))
    rules = Rules()
    members = MemberService(repos.members, clock)
    catalog = CatalogService(repos.titles, repos.copies)
    fines = FineService(repos.fines, CappedFinePolicy(rules.fine_per_day, rules.max_fine), clock)
    loans = LoanService(
        repos.loans, repos.copies, repos.reservations, fines, rules, clock, DummyNotifier(), repos.members, repos.titles
    )

    m = members.register("Isa", "isa@example.com")
    catalog.add_title("CR-1", "Clean Code", "Robert Martin", copies=1)
    loan = loans.borrow(m.member_id, "CR-1-001")

    # 30 days overdue -> uncapped would be 15.00, capped is 10.00
    clock.current = loan.due_date + timedelta(days=30)
    loans.return_copy("CR-1-001")
    fine = repos.fines.find_by_loan(loan.loan_id)
    assert fine is not None and fine.amount == Decimal("10.00")
    repos.close()
