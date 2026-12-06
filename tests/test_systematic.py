from datetime import date, datetime, timedelta
from decimal import Decimal
import logging
import time
import pytest

from library.domain import Copy, Loan, Member, Reservation, Title
from library.errors import InvalidStateError, RuleViolationError
from library.infra.sqlite import SqliteRepositories
from library.infra.system import ConsoleNotifier
from library.policies import FlatRateFinePolicy
from library.rules import Rules
from library.services.catalog import CatalogService
from library.services.fine import FineService
from library.services.loan import LoanService
from library.services.member import MemberService
from library.services.reservation import ReservationService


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


def make_env(start: date = date(2026, 12, 1)):
    repos = SqliteRepositories(":memory:")
    clock = MutableClock(start)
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
    return repos, clock, notifier, members, catalog, fines, loans, reservations


# --- 1. Boundary Value Analysis (BVA) & Equivalence Partitioning (EP) ---

@pytest.mark.parametrize("existing_loans,should_succeed", [(4, True), (5, False)])
def test_bva_active_loan_limit(existing_loans, should_succeed):
    repos, _, _, members, catalog, _, loans, _ = make_env()
    m = members.register("Isa", "isa@example.com")
    for i in range(6):
        catalog.add_title(f"BVA-{i}", f"Title {i}", "Author", copies=1)
    for i in range(existing_loans):
        loans.borrow(m.member_id, f"BVA-{i}-001")

    if should_succeed:
        loan = loans.borrow(m.member_id, "BVA-5-001")
        assert loan.status == "ACTIVE"
    else:
        with pytest.raises(RuleViolationError) as exc:
            loans.borrow(m.member_id, "BVA-5-001")
        assert "BR-02" in str(exc.value)
    repos.close()


@pytest.mark.parametrize("overdue_days,should_succeed", [(9, True), (10, False)])
def test_bva_fine_block_threshold(overdue_days, should_succeed):
    # 9 days * 0.50 = 4.50 (allowed); 10 days * 0.50 = 5.00 (blocked)
    repos, clock, _, members, catalog, fines, loans, _ = make_env(date(2026, 11, 1))
    m = members.register("Isa", "isa@example.com")
    catalog.add_title("F-1", "Book 1", "Author", copies=1)
    catalog.add_title("F-2", "Book 2", "Author", copies=1)

    loans.borrow(m.member_id, "F-1-001")
    clock.current = date(2026, 11, 15) + timedelta(days=overdue_days)
    loans.return_copy("F-1-001")

    if should_succeed:
        assert fines.unpaid_total(m.member_id) == Decimal("4.50")
        loan = loans.borrow(m.member_id, "F-2-001")
        assert loan.status == "ACTIVE"
    else:
        assert fines.unpaid_total(m.member_id) == Decimal("5.00")
        with pytest.raises(RuleViolationError) as exc:
            loans.borrow(m.member_id, "F-2-001")
        assert "BR-06" in str(exc.value)
    repos.close()


@pytest.mark.parametrize("days_overdue,expected_fine", [(0, None), (1, Decimal("0.50")), (10, Decimal("5.00"))])
def test_ep_bva_overdue_fine_calculation(days_overdue, expected_fine):
    repos, clock, _, members, catalog, _, loans, _ = make_env(date(2026, 11, 1))
    m = members.register("Isa", "isa@example.com")
    catalog.add_title("FINE-1", "Book", "Author", copies=1)
    loan = loans.borrow(m.member_id, "FINE-1-001")

    clock.current = date(2026, 11, 15) + timedelta(days=days_overdue)
    loans.return_copy("FINE-1-001")
    fine = repos.fines.find_by_loan(loan.loan_id)
    if expected_fine is None:
        assert fine is None
    else:
        assert fine is not None and fine.amount == expected_fine
    repos.close()


# --- 2. Decision Table Testing (Renewal Eligibility: BR-03, BR-04) ---

@pytest.mark.parametrize(
    "is_overdue,prior_renewals,has_reservation,expected_ok",
    [
        (False, 0, False, True),
        (False, 1, False, True),
        (False, 2, False, False),
        (True, 0, False, False),
        (False, 0, True, False),
    ],
)
def test_decision_table_renewal(is_overdue, prior_renewals, has_reservation, expected_ok):
    repos, clock, _, members, catalog, _, loans, reservations = make_env(date(2026, 12, 1))
    m1 = members.register("Isa", "isa@example.com")
    m2 = members.register("Ali", "ali@example.com")
    catalog.add_title("DT-1", "Clean Code", "Robert Martin", copies=1)
    loan = loans.borrow(m1.member_id, "DT-1-001")

    for _ in range(prior_renewals):
        loan = loans.renew(m1.member_id, loan.loan_id)

    if has_reservation:
        reservations.reserve(m2.member_id, "DT-1")

    if is_overdue:
        clock.current = loan.due_date + timedelta(days=1)

    if expected_ok:
        renewed = loans.renew(m1.member_id, loan.loan_id)
        assert renewed.renewal_count == prior_renewals + 1
    else:
        with pytest.raises(RuleViolationError):
            loans.renew(m1.member_id, loan.loan_id)
    repos.close()


# --- 3. State Transition Testing (Copy & Loan) ---

def test_state_transitions_copy_and_loan():
    repos, _, _, members, catalog, _, loans, reservations = make_env()
    m1 = members.register("Isa", "isa@example.com")
    m2 = members.register("Ali", "ali@example.com")
    catalog.add_title("ST-1", "Refactoring", "Martin Fowler", copies=1)

    # AVAILABLE -> ON_LOAN -> HELD -> ON_LOAN -> AVAILABLE
    assert repos.copies.get_by_barcode("ST-1-001").status == "AVAILABLE"
    loan1 = loans.borrow(m1.member_id, "ST-1-001")
    assert repos.copies.get_by_barcode("ST-1-001").status == "ON_LOAN"
    assert loan1.status == "ACTIVE"

    reservations.reserve(m2.member_id, "ST-1")
    loans.return_copy("ST-1-001")
    assert repos.copies.get_by_barcode("ST-1-001").status == "HELD"
    assert repos.loans.get(loan1.loan_id).status == "RETURNED"

    # Invalid transition: renewing a RETURNED loan
    with pytest.raises(InvalidStateError):
        loans.renew(m1.member_id, loan1.loan_id)

    loan2 = loans.borrow(m2.member_id, "ST-1-001")
    assert repos.copies.get_by_barcode("ST-1-001").status == "ON_LOAN"
    loans.return_copy("ST-1-001")
    assert repos.copies.get_by_barcode("ST-1-001").status == "AVAILABLE"

    catalog.mark_lost("ST-1-001")
    assert repos.copies.get_by_barcode("ST-1-001").status == "LOST"
    repos.close()


# --- 4. Property-Based Style Test (from Lecture 7) ---

@pytest.mark.parametrize("day_offset", [0, 1, 5, 10, 14])
def test_property_renewal_never_moves_due_date_backwards(day_offset):
    repos, clock, _, members, catalog, _, loans, _ = make_env(date(2026, 12, 1))
    m = members.register("Isa", "isa@example.com")
    catalog.add_title(f"PROP-{day_offset}", "Book", "Author", copies=1)
    loan = loans.borrow(m.member_id, f"PROP-{day_offset}-001")
    old_due = loan.due_date

    clock.current = date(2026, 12, 1) + timedelta(days=day_offset)
    renewed = loans.renew(m.member_id, loan.loan_id)
    assert renewed.due_date > old_due
    repos.close()


# --- 5. Non-Functional Requirement Tests (NFR-01, NFR-02) ---

def test_nfr01_performance_with_10000_copies_and_1000_members():
    repos, _, _, _, _, _, loans, _ = make_env()
    cur = repos.connection.cursor()
    cur.executemany(
        "INSERT INTO member (name, email, status, registered_on) VALUES (?, ?, 'ACTIVE', '2026-12-01')",
        [(f"Member {i}", f"m{i}@example.com") for i in range(1000)],
    )
    cur.execute("INSERT INTO title (isbn, name, author) VALUES ('PERF-ISBN', 'Perf Book', 'Author')")
    title_id = cur.lastrowid
    cur.executemany(
        "INSERT INTO copy (barcode, title_id, status) VALUES (?, ?, 'AVAILABLE')",
        [(f"PERF-{i:05d}", title_id) for i in range(10000)],
    )
    repos.connection.commit()

    t0 = time.perf_counter()
    loan = loans.borrow(1, "PERF-05000")
    t_borrow = time.perf_counter() - t0

    t1 = time.perf_counter()
    loans.renew(1, loan.loan_id)
    t_renew = time.perf_counter() - t1

    t2 = time.perf_counter()
    loans.return_copy("PERF-05000")
    t_return = time.perf_counter() - t2

    assert t_borrow <= 1.0
    assert t_renew <= 1.0
    assert t_return <= 1.0
    repos.close()


def test_nfr02_notifier_logs_contain_no_name_or_email(caplog):
    notifier = ConsoleNotifier()
    with caplog.at_level(logging.INFO, logger="library"):
        notifier.hold_ready(42, "Clean Code")
    log_text = caplog.text
    assert "member_id=42" in log_text
    assert "@" not in log_text
    assert "Isa" not in log_text
