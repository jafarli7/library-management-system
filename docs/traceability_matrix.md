# Traceability Matrix: Library Management System

**Student:** Isa Jafarli | **Group:** M636i | **Date:** 06.12.2026

## 1. Functional Requirements Traceability
| Req ID | Priority | Use Case | Design Element (Diagram / Class) | Code Module | Test Cases |
|---|---|---|---|---|---|
| FR-01 | Must | UC-01 | Fig. 1, 7; `MemberService`, `Member` | `services/member.py`, `domain.py` | TC-01, TC-02, TC-23 |
| FR-02 | Must | UC-07 | Fig. 1, 13; `CatalogService`, `Title`, `Copy` | `services/catalog.py`, `domain.py` | TC-03, TC-23 |
| FR-03 | Should | UC-07 | Fig. 1, 13; `CatalogService.search` | `services/catalog.py` | TC-03, TC-23 |
| FR-04 | Must | UC-02 | Fig. 1, 3, 8; `LoanService.borrow` | `services/loan.py`, `domain.py` | TC-04, TC-05, TC-06, TC-07, TC-08, TC-23 |
| FR-05 | Must | UC-03 | Fig. 1, 3, 9; `LoanService.return_copy` | `services/loan.py`, `domain.py` | TC-09, TC-10, TC-19, TC-23 |
| FR-06 | Must | UC-04 | Fig. 1, 3, 10; `LoanService.renew` | `services/loan.py`, `domain.py` | TC-11, TC-12, TC-13, TC-14, TC-15, TC-23 |
| FR-07 | Must | UC-05 | Fig. 1, 11; `ReservationService.reserve` | `services/reservation.py`, `domain.py` | TC-16, TC-17 |
| FR-08 | Should | UC-05 | Fig. 1, 11; `ReservationService.cancel` | `services/reservation.py` | TC-17 |
| FR-09 | Must | UC-03 | Fig. 1, 9; `LoanService.return_copy` | `services/loan.py` | TC-10, TC-17 |
| FR-10 | Must | UC-03 | Fig. 1, 6, 9; `FineService.charge`, `CappedFinePolicy` (CR-01) | `services/fine.py`, `policies.py` | TC-09, `test_cr01_capped_fine.py` |
| FR-11 | Must | UC-06 | Fig. 1, 12; `FineService.pay`, `Fine` | `services/fine.py`, `domain.py` | TC-18, TC-23 |
| FR-12 | Could | UC-07 | Fig. 1, 13; `CatalogService.mark_lost` | `services/catalog.py` | TC-19 |
| FR-13 | Should | UC-02 | Fig. 1, 6; `LoanService.list_active_loans` | `services/loan.py`, `cli.py` | TC-23 |
| FR-14 | Should | UC-03 | Fig. 6, 9; `Notifier`, `ConsoleNotifier` | `ports.py`, `infra/system.py` | TC-10, TC-21 |
| FR-15 | Won't | — | Out of scope (online payment, e-books) | — | *None (Won't)* |
| FR-16 | Won't | — | Out of scope (multiple branches) | — | *None (Won't)* |
| FR-17 | Won't | — | Out of scope (password authentication) | — | *None (Won't)* |

## 2. Non-Functional Requirements Traceability
| Req ID | Priority | Design Element | Code Module | Verification / Test Cases |
|---|---|---|---|---|
| NFR-01 | Must | Fig. 14; SQLite repositories | `infra/sqlite.py`, `services/loan.py` | TC-20 (`test_nfr01_performance_with_10000_copies_and_1000_members`) |
| NFR-02 | Must | Fig. 6; `ConsoleNotifier` | `infra/system.py` | TC-21 (`test_nfr02_notifier_logs_contain_no_name_or_email`) |
| NFR-03 | Should | Fig. 6; `CLI`, `RuleViolationError` | `cli.py`, `errors.py` | TC-23 (`test_cli_refusal_returns_nonzero_and_names_rule`) |
| NFR-04 | Must | Fig. 14; `SqliteRepositories.transaction` | `infra/sqlite.py`, `cli.py` | TC-22 (`test_sqlite_roundtrip_and_transaction_rollback`) |
| NFR-05 | Must | Test suite & coverage config | `pytest.ini`, `tests/` | `pytest --cov=library` (**94% > 80%**) |
| NFR-06 | Should | Standard library + `pytest` only | `requirements.txt`, `README.md` | Verified by clean `.venv` setup on Windows |

## 3. Gap & Orphan Analysis
- **Requirements without automated tests:** `FR-15`, `FR-16`, `FR-17` (all **Won't**-priority and intentionally unimplemented per Section 2.2 of `requirements_specification.md`). Every **Must**, **Should**, and **Could** requirement has at least one automated test.
- **Tests without a requirement:** **None** — all 39 automated tests trace directly to at least one `FR` or `NFR` above.
