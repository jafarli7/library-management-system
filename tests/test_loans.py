from datetime import date, datetime
from decimal import Decimal
import pytest

from library.domain import Reservation
from library.errors import RuleViolationError
from library.infra.sqlite import SqliteRepositories
from library.policies import FlatRateFinePolicy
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


class MockNotifier:
    def __init__(self) -> None:
        self.calls: list[tuple[int, str]] = []

    def hold_ready(self, member_id: int, title_name: str) -> None:
        self.calls.append((member_id, title_name))


def make_env():
    repos = SqliteRepositories(":memory:")
    clock = MutableClock(date(2026, 12, 1))
    notifier = MockNotifier()
    rules = Rules()
    members = MemberService(repos.members, clock)
    catalog = CatalogService(repos.titles, repos.copies)
    fines = FineService(repos.fines, FlatRateFinePolicy(rules.fine_per_day), clock)
    loans = LoanService(
        repos.loans, repos.copies, repos.reservations, fines, rules, clock, notifier, repos.members, repos.titles
    )
    return repos, clock, notifier, members, catalog, fines, loans


def test_borrow_max_loans_and_fine_block():
    repos, clock, _, members, catalog, fines, loans = make_env()
    m1 = members.register("Isa", "isa@example.com")
    for i in range(6):
        catalog.add_title(f"ISBN-{i}", f"Book {i}", "Author", copies=1)

    for i in range(5):
        loans.borrow(m1.member_id, f"ISBN-{i}-001")

    with pytest.raises(RuleViolationError) as exc:
        loans.borrow(m1.member_id, "ISBN-5-001")
    assert "BR-02" in str(exc.value)

    # Return one book 10 days overdue -> 5.00 fine -> blocks borrowing (BR-06)
    clock.current = date(2026, 12, 25)
    loans.return_copy("ISBN-0-001")
    assert fines.unpaid_total(m1.member_id) == Decimal("5.00")

    with pytest.raises(RuleViolationError) as exc2:
        loans.borrow(m1.member_id, "ISBN-5-001")
    assert "BR-06" in str(exc2.value)
    repos.close()


def test_renew_limits_overdue_and_reserved():
    repos, clock, _, members, catalog, _, loans = make_env()
    m1 = members.register("Isa", "isa@example.com")
    m2 = members.register("Ali", "ali@example.com")
    t = catalog.add_title("100", "Design Patterns", "GoF", copies=1)

    loan = loans.borrow(m1.member_id, "100-001")
    loan = loans.renew(m1.member_id, loan.loan_id)
    loan = loans.renew(m1.member_id, loan.loan_id)
    assert loan.renewal_count == 2

    with pytest.raises(RuleViolationError) as exc:
        loan = loans.renew(m1.member_id, loan.loan_id)
    assert "BR-03" in str(exc.value)

    # New loan: overdue blocks renewal (BR-04)
    catalog.add_title("200", "TDD", "Kent Beck", copies=1)
    loan2 = loans.borrow(m1.member_id, "200-001")
    clock.current = date(2026, 12, 20)
    with pytest.raises(RuleViolationError) as exc2:
        loans.renew(m1.member_id, loan2.loan_id)
    assert "BR-04" in str(exc2.value)

    # Active reservation blocks renewal (BR-04)
    clock.current = date(2026, 12, 1)
    catalog.add_title("300", "Clean Architecture", "Robert Martin", copies=1)
    loan3 = loans.borrow(m2.member_id, "300-001")
    t3 = repos.titles.find_by_isbn("300")
    repos.reservations.add(Reservation(None, m1.member_id, t3.title_id, None, datetime(2026, 12, 2, 10, 0), "WAITING"))
    with pytest.raises(RuleViolationError) as exc3:
        loans.renew(m2.member_id, loan3.loan_id)
    assert "BR-04" in str(exc3.value)
    repos.close()


def test_return_holds_for_waiting_reservation_and_notifies():
    repos, _, notifier, members, catalog, _, loans = make_env()
    m1 = members.register("Isa", "isa@example.com")
    m2 = members.register("Ali", "ali@example.com")
    t = catalog.add_title("400", "Domain-Driven Design", "Eric Evans", copies=1)

    loans.borrow(m1.member_id, "400-001")
    res = repos.reservations.add(Reservation(None, m2.member_id, t.title_id, None, datetime(2026, 12, 1, 9, 0), "WAITING"))

    loans.return_copy("400-001")
    assert repos.copies.get_by_barcode("400-001").status == "HELD"
    assert repos.reservations.get(res.reservation_id).status == "READY"
    assert notifier.calls == [(m2.member_id, "Domain-Driven Design")]

    # m2 can borrow the HELD copy and reservation becomes FULFILLED (AC-04.7)
    loans.borrow(m2.member_id, "400-001")
    assert repos.reservations.get(res.reservation_id).status == "FULFILLED"
    repos.close()
