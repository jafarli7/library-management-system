from datetime import date
from decimal import Decimal
import pytest

from library.domain import Copy, Loan, Member, Title
from library.infra.sqlite import SqliteRepositories
from library.policies import FlatRateFinePolicy


def test_loan_overdue_and_extend():
    loan = Loan(
        loan_id=1,
        member_id=1,
        copy_id=1,
        loan_date=date(2026, 11, 1),
        due_date=date(2026, 11, 15),
    )
    assert not loan.is_overdue(date(2026, 11, 15))
    assert loan.days_overdue(date(2026, 11, 15)) == 0
    assert loan.is_overdue(date(2026, 11, 16))
    assert loan.days_overdue(date(2026, 11, 18)) == 3

    loan.extend(14)
    assert loan.due_date == date(2026, 11, 29)
    assert loan.renewal_count == 1


def test_flat_rate_fine_policy():
    policy = FlatRateFinePolicy(Decimal("0.50"))
    assert policy.calculate(0) == Decimal("0.00")
    assert policy.calculate(1) == Decimal("0.50")
    assert policy.calculate(10) == Decimal("5.00")


def test_sqlite_roundtrip_and_transaction_rollback():
    repos = SqliteRepositories(":memory:")
    with repos.transaction():
        m = repos.members.add(Member(None, "Isa Jafarli", "isa@example.com", registered_on=date(2026, 12, 1)))
        t = repos.titles.add(Title(None, "9780132350884", "Clean Code", "Robert Martin"))
        repos.copies.add(Copy(None, "BC-001", t.title_id))

    assert repos.members.find_by_email("isa@example.com").member_id == m.member_id
    assert repos.copies.get_by_barcode("BC-001").is_available()

    with pytest.raises(RuntimeError):
        with repos.transaction():
            repos.copies.add(Copy(None, "BC-002", t.title_id))
            raise RuntimeError("simulated failure")

    assert repos.copies.get_by_barcode("BC-002") is None
    repos.close()
