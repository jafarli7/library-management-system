from datetime import date
import pytest

from library.errors import RuleViolationError
from library.infra.sqlite import SqliteRepositories
from library.policies import FlatRateFinePolicy
from library.rules import Rules
from library.services.catalog import CatalogService
from library.services.fine import FineService
from library.services.loan import LoanService
from library.services.member import MemberService
from library.services.reservation import ReservationService


class FixedClock:
    def __init__(self, current: date) -> None:
        self._current = current

    def today(self) -> date:
        return self._current


class MockNotifier:
    def __init__(self) -> None:
        self.calls: list[tuple[int, str]] = []

    def hold_ready(self, member_id: int, title_name: str) -> None:
        self.calls.append((member_id, title_name))


def make_env():
    repos = SqliteRepositories(":memory:")
    clock = FixedClock(date(2026, 12, 1))
    notifier = MockNotifier()
    rules = Rules()
    members = MemberService(repos.members, clock)
    catalog = CatalogService(repos.titles, repos.copies)
    fines = FineService(repos.fines, FlatRateFinePolicy(rules.fine_per_day), clock)
    loans = LoanService(
        repos.loans, repos.copies, repos.reservations, fines, rules, clock, notifier, repos.members, repos.titles
    )
    reservations = ReservationService(
        repos.reservations, repos.copies, repos.loans, repos.titles, repos.members, notifier
    )
    return repos, notifier, members, catalog, loans, reservations


def test_reserve_blocks_when_available_or_already_borrowed_or_duplicate():
    repos, _, members, catalog, loans, reservations = make_env()
    m1 = members.register("Isa", "isa@example.com")
    m2 = members.register("Ali", "ali@example.com")
    catalog.add_title("500", "Clean Code", "Robert Martin", copies=1)

    # Copy is available -> BR-08
    with pytest.raises(RuleViolationError) as exc1:
        reservations.reserve(m2.member_id, "500")
    assert "BR-08" in str(exc1.value)

    # m1 borrows the only copy -> m1 cannot reserve own borrowed title -> BR-08
    loans.borrow(m1.member_id, "500-001")
    with pytest.raises(RuleViolationError) as exc2:
        reservations.reserve(m1.member_id, "500")
    assert "BR-08" in str(exc2.value)

    # m2 reserves -> succeeds; m2 tries duplicate reservation -> BR-08
    r = reservations.reserve(m2.member_id, "500")
    assert r.status == "WAITING"
    with pytest.raises(RuleViolationError) as exc3:
        reservations.reserve(m2.member_id, "500")
    assert "BR-08" in str(exc3.value)
    repos.close()


def test_fifo_queue_and_cancel_ready_promotes_next():
    repos, notifier, members, catalog, loans, reservations = make_env()
    m1 = members.register("Isa", "isa@example.com")
    m2 = members.register("Ali", "ali@example.com")
    m3 = members.register("Sara", "sara@example.com")
    catalog.add_title("600", "Refactoring", "Martin Fowler", copies=1)

    loans.borrow(m1.member_id, "600-001")
    r2 = reservations.reserve(m2.member_id, "600")
    r3 = reservations.reserve(m3.member_id, "600")

    # m1 returns -> r2 becomes READY
    loans.return_copy("600-001")
    assert repos.reservations.get(r2.reservation_id).status == "READY"
    assert repos.reservations.get(r3.reservation_id).status == "WAITING"

    # m2 cancels READY reservation -> r3 becomes READY and notified
    reservations.cancel(m2.member_id, r2.reservation_id)
    assert repos.reservations.get(r2.reservation_id).status == "CANCELLED"
    assert repos.reservations.get(r3.reservation_id).status == "READY"
    assert notifier.calls[-1] == (m3.member_id, "Refactoring")
    repos.close()
