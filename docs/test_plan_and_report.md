# Test Plan and Test Report: Library Management System

**Student:** Isa Jafarli  
**Group:** M636i  
**Course:** Modern Software Engineering  
**Date:** 06.12.2026  

---

## 1. Test Strategy

### 1.1 Levels of Testing (Test Pyramid)
Following the test pyramid from Lecture 7, the suite is structured with many fast, isolated unit tests at the base, integration tests against an in-memory SQLite database in the middle, and a small number of end-to-end CLI workflow tests at the top:

- **Unit tests:** Domain entities (`Loan.is_overdue`, `Loan.days_overdue`, `Loan.extend`), fine policies (`FlatRateFinePolicy`), and isolated service logic using test doubles.
- **Integration tests:** Services wired to `SqliteRepositories(":memory:")` verifying SQL queries, constraints, foreign keys, and transaction rollbacks (`NFR-04`).
- **System / End-to-End tests:** `CLI.run_command(...)` executing full user journeys against a temporary SQLite file (`tests/test_cli.py`).

### 1.2 Tools and Test Doubles
- **Runner & Coverage:** `pytest 9.2.0` with `pytest-cov 7.1.0` on Python `3.11.9`.
- **Test Doubles:**
  - `FixedClock` / `MutableClock` (**Stub**): supplies deterministic dates so overdue and renewal logic never depends on the system clock.
  - `MockNotifier` (**Mock**): records `hold_ready(member_id, title_name)` calls so tests verify notifications without side effects.
  - `:memory:` SQLite (**Fake / In-memory DB**): fast, real SQLite database reset per test.

### 1.3 Entry and Exit Criteria
- **Entry criteria:** All Must-priority requirements (`FR-01`, `FR-02`, `FR-04`–`FR-07`, `FR-09`–`FR-11`, `NFR-01`, `NFR-02`, `NFR-04`, `NFR-05`) are implemented and match `docs/models.md`.
- **Exit criteria:** 100% of automated tests pass, line coverage of domain/service logic is at least 80% (`NFR-05`), and all Critical/High defects are resolved.

---

## 2. Systematic Test Design Techniques

1. **Equivalence Partitioning (EP) & Boundary Value Analysis (BVA):**
   - Active loans limit (`BR-02`): 4 active loans (allowed) vs. 5 active loans (blocked).
   - Fine block threshold (`BR-06`): `4.50` unpaid (allowed) vs. `5.00` unpaid (blocked).
   - Overdue fine calculation (`BR-05`, `FR-10`): 0 days (`0.00`), 1 day (`0.50`), 10 days (`5.00`).
2. **Decision Table Testing (Renewal Eligibility — `BR-03`, `BR-04`, `FR-06`):**
   - Combinations of `is_overdue`, `prior_renewals >= 2`, and `has_active_reservation`.
3. **State Transition Testing:**
   - `Copy` transitions: `AVAILABLE -> ON_LOAN -> HELD -> ON_LOAN -> AVAILABLE -> LOST`.
   - `Loan` transitions: `ACTIVE -> RETURNED`, and invalid transition `RETURNED -> renew` (`InvalidStateError`).
4. **Use-Case Based & Property-Based Tests:**
   - End-to-end CLI workflows (`UC-01`–`UC-07`) and property check that renewing an eligible loan always moves `due_date` strictly forward.

---

## 3. Test Cases and Execution Results

All 33 test cases were executed on `06.12.2026` via `pytest -v --cov=library --cov-report=term-missing`.

| ID | Requirement | Technique | Input | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|---|
| TC-01 | FR-01 | Use-Case | Register `"Isa Jafarli"`, `"Isa@Example.com"` | Member created, email normalized | `member_id=1`, `isa@example.com` | Pass |
| TC-02 | FR-01 | EP (Invalid) | Register duplicate email `isa@example.com` | `DuplicateEmailError` raised | `DuplicateEmailError` raised | Pass |
| TC-03 | FR-02, FR-03 | Use-Case | Add `"Clean Code"` (2 copies), search `"Clean"` | 2 available copies, 1 search hit | `count_available=2`, 1 hit | Pass |
| TC-04 | FR-04, BR-02 | BVA | Member with 4 active loans borrows 5th | Borrow succeeds (`ACTIVE`) | Loan created (`ACTIVE`) | Pass |
| TC-05 | FR-04, BR-02 | BVA | Member with 5 active loans borrows 6th | `RuleViolationError` naming `BR-02` | `RuleViolationError [BR-02]` | Pass |
| TC-06 | FR-04, BR-06 | BVA | Member with `4.50` unpaid fines borrows | Borrow succeeds (`ACTIVE`) | Loan created (`ACTIVE`) | Pass |
| TC-07 | FR-04, BR-06 | BVA | Member with `5.00` unpaid fines borrows | `RuleViolationError` naming `BR-06` | `RuleViolationError [BR-06]` | Pass |
| TC-08 | FR-04 (AC-04.7) | State Trans. | Member borrows copy `HELD` for their `READY` hold | Borrow succeeds, hold `FULFILLED` | Loan `ACTIVE`, hold `FULFILLED` | Pass |
| TC-09 | FR-05, FR-10 | BVA | Return copy 0, 1, and 10 days overdue | Fines: `None`, `0.50`, `5.00` | `None`, `0.50`, `5.00` | Pass |
| TC-10 | FR-09, FR-14 | Use-Case | Return copy with waiting reservation | Copy `HELD`, hold `READY`, notified | `HELD`, `READY`, notifier called | Pass |
| TC-11 | FR-06, BR-03 | Decision Table | Renew with 0 or 1 prior renewals | Due date +14 days, count +1 | Extended +14 days, count=1,2 | Pass |
| TC-12 | FR-06, BR-03 | Decision Table | Renew with 2 prior renewals | `RuleViolationError [BR-03]` | `RuleViolationError [BR-03]` | Pass |
| TC-13 | FR-06, BR-04 | Decision Table | Renew overdue loan | `RuleViolationError [BR-04]` | `RuleViolationError [BR-04]` | Pass |
| TC-14 | FR-06, BR-04 | Decision Table | Renew title with active reservation | `RuleViolationError [BR-04]` | `RuleViolationError [BR-04]` | Pass |
| TC-15 | FR-06 | Property-Based | Renew at day offsets 0, 1, 5, 10, 14 | `new_due > old_due` for all | `new_due > old_due` (5/5) | Pass |
| TC-16 | FR-07, BR-08 | EP (Invalid) | Reserve when available / already borrowed / duplicate | `RuleViolationError [BR-08]` | `RuleViolationError [BR-08]` | Pass |
| TC-17 | FR-08, BR-07 | State Trans. | Cancel `READY` hold with 2nd waiting member | 2nd hold promoted to `READY` | Hold `READY`, member notified | Pass |
| TC-18 | FR-11 | Use-Case | Pay unpaid fine, then pay again | First `PAID`, second `InvalidStateError` | `PAID`, then `InvalidStateError` | Pass |
| TC-19 | FR-12 | State Trans. | Mark copy lost; renew `RETURNED` loan | Copy `LOST`; `InvalidStateError` | `LOST`; `InvalidStateError` | Pass |
| TC-20 | NFR-01 | Performance | Borrow, renew, return with 10k copies, 1k members | Each operation `<= 1.0s` | All 3 `< 1.0s` (suite `0.63s`) | Pass |
| TC-21 | NFR-02 | Privacy | Inspect `ConsoleNotifier` log output | Contains `member_id`, no name/email | `member_id=42`, no PII | Pass |
| TC-22 | NFR-04 | Atomicity | Raise error inside `repos.transaction()` | Partial insert rolled back | Copy `BC-002` absent | Pass |
| TC-23 | UC-01..UC-07 | System (CLI) | Full CLI workflow + refusal exit code | Exit `0` on flow, `1` + `BR-08` on err | Exit `0`, then `1` + `BR-08` | Pass |

---

## 4. Code Coverage Report

Command executed: `pytest -v --cov=library --cov-report=term-missing`  
Result: **33 passed in 0.63s**, **94% total line coverage** (644 statements, 41 missed).

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| `src/library/cli.py` | 119 | 11 | 91% |
| `src/library/domain.py` | 69 | 1 | 99% |
| `src/library/errors.py` | 15 | 0 | 100% |
| `src/library/infra/sqlite.py` | 167 | 0 | 100% |
| `src/library/infra/system.py` | 11 | 1 | 91% |
| `src/library/policies.py` | 8 | 0 | 100% |
| `src/library/ports.py` | 13 | 0 | 100% |
| `src/library/rules.py` | 10 | 0 | 100% |
| `src/library/services/catalog.py` | 36 | 7 | 81% |
| `src/library/services/fine.py` | 27 | 1 | 96% |
| `src/library/services/loan.py` | 96 | 9 | 91% |
| `src/library/services/member.py` | 16 | 1 | 94% |
| `src/library/services/reservation.py` | 57 | 10 | 82% |
| **TOTAL** | **644** | **41** | **94%** |

### What Coverage Does and Does Not Tell Us
As covered in Lecture 7, line coverage only tells us **which lines were executed** (and therefore highlights untested branches such as defensive `None` checks). It does **not** prove that the tested code is correct: a test with no assertions can reach 100% line coverage while verifying nothing. Similarly, mutation testing (for example, changing `>=` to `>` on `max_renewals` or `fine_block_limit`) is only caught because our BVA tests explicitly assert both sides of every boundary (`4` vs `5` loans, `4.50` vs `5.00` fines, `1` vs `2` renewals).

---

## 5. Defect Log

| ID | Description | Severity | How Found | How Fixed |
|---|---|---|---|---|
| DEF-01 | `test_renew_limits_overdue_and_reserved` failed with `AssertionError: assert 0 == 2` because `SqliteLoanRepository.get()` returns a new `Loan` instance, so the caller's old `loan` variable was not updated after `loans.renew(...)`. | Low | Unit test run (`pytest`) in Step 4.3 | Updated the test to capture the returned `Loan` instance (`loan = loans.renew(...)`). |
| DEF-02 | `CatalogService.mark_lost()` updates `Copy.status` to `LOST` without closing an active `Loan` if the copy is currently `ON_LOAN`. | Low | Code inspection during state-transition test design | Documented as a known scope boundary (`FR-12` is Could-priority; `CatalogService` is intentionally decoupled from `LoanRepository`). |
