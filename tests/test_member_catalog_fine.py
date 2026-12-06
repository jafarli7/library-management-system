from datetime import date
from decimal import Decimal
import pytest

from library.domain import Loan
from library.errors import DuplicateEmailError, DuplicateIsbnError, InvalidStateError
from library.infra.sqlite import SqliteRepositories
from library.policies import FlatRateFinePolicy
from library.services.catalog import CatalogService
from library.services.fine import FineService
from library.services.member import MemberService


class FixedClock:
    def __init__(self, current: date) -> None:
        self._current = current

    def today(self) -> date:
        return self._current


def test_member_register_and_duplicate_email():
    repos = SqliteRepositories(":memory:")
    svc = MemberService(repos.members, FixedClock(date(2026, 12, 1)))
    m = svc.register("Isa Jafarli", "Isa@Example.com")
    assert m.member_id is not None
    assert m.email == "isa@example.com"

    with pytest.raises(DuplicateEmailError):
        svc.register("Other", "isa@example.com")
    repos.close()


def test_catalog_add_search_and_mark_lost():
    repos = SqliteRepositories(":memory:")
    svc = CatalogService(repos.titles, repos.copies)
    t = svc.add_title("978-0132350884", "Clean Code", "Robert Martin", copies=2)
    assert repos.copies.count_available(t.title_id) == 2

    results = svc.search("Clean")
    assert len(results) == 1 and results[0].isbn == "978-0132350884"

    with pytest.raises(DuplicateIsbnError):
        svc.add_title("978-0132350884", "Duplicate", "Someone", copies=1)

    lost_copy = svc.mark_lost("978-0132350884-001")
    assert lost_copy.status == "LOST"
    assert repos.copies.count_available(t.title_id) == 1
    repos.close()


def test_fine_charge_and_pay():
    repos = SqliteRepositories(":memory:")
    clock = FixedClock(date(2026, 12, 6))
    members = MemberService(repos.members, clock)
    catalog = CatalogService(repos.titles, repos.copies)
    fines = FineService(repos.fines, FlatRateFinePolicy(Decimal("0.50")), clock)

    m = members.register("Isa", "isa@example.com")
    t = catalog.add_title("111", "Refactoring", "Martin Fowler", copies=1)
    copy = repos.copies.get_by_barcode("111-001")
    loan = repos.loans.add(Loan(None, m.member_id, copy.copy_id, date(2026, 11, 1), date(2026, 11, 15)))

    assert fines.charge(loan, 0) is None
    fine = fines.charge(loan, 10)
    assert fine is not None and fine.amount == Decimal("5.00")
    assert fines.unpaid_total(m.member_id) == Decimal("5.00")

    paid = fines.pay(fine.fine_id)
    assert paid.status == "PAID"
    assert fines.unpaid_total(m.member_id) == Decimal("0.00")

    with pytest.raises(InvalidStateError):
        fines.pay(fine.fine_id)
    repos.close()
