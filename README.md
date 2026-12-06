# Library Management System

**Student:** Isa Jafarli  
**Group:** M636i  
**Course:** Modern Software Engineering — Individual Project (SWE_P1)  

A command-line Library Management System built in Python 3.11+ with SQLite, following a layered architecture (CLI -> Services -> Domain/Ports -> SQLite Infrastructure).

## Repository Structure
- `docs/` — Requirements specification (v1.2), analysis and design models (.md + Mermaid .mmd and .png in `docs/diagrams/`), test plan and report, traceability matrix, CR-01 impact analysis, code review checklist, and reflection.
- `src/library/` — Application source code (`domain.py`, `rules.py`, `policies.py`, `ports.py`, `errors.py`, `services/`, `infra/`, `cli.py`).
- `tests/` — Automated unit, integration, systematic (EP/BVA, decision table, state transition), NFR, and CLI tests.
- `run_tests.ps1` — One-command test runner with coverage report.

## Setup and Installation (Windows PowerShell)

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt

(On Linux/macOS: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`)

## Configuration
Default business rules are defined in `src/library/rules.py` (`Rules` dataclass):
- Loan period: `14` days (`BR-01`)
- Max active loans per member: `5` (`BR-02`)
- Max renewals per loan: `2`, adding `14` days each (`BR-03`)
- Overdue fine: `0.50` per calendar day, capped at `10.00` per loan (`BR-05`, `CR-01`)
- Borrowing fine-block threshold: `5.00` (`BR-06`)

The SQLite database file defaults to `library.db` in the working directory (override with `--db <path>`).

## Running the Application

    python -m library.cli register "Isa Jafarli" "isa@example.com"
    python -m library.cli add-title "978-0132350884" "Clean Code" "Robert Martin" --copies 2
    python -m library.cli search "Clean"
    python -m library.cli borrow 1 "978-0132350884-001"
    python -m library.cli loans 1
    python -m library.cli renew 1 1
    python -m library.cli return "978-0132350884-001"
    python -m library.cli reserve 1 "978-0132350884"
    python -m library.cli cancel-reservation 1 1
    python -m library.cli pay 1
    python -m library.cli lost "978-0132350884-002"

## Running Tests
Run all automated tests and view line coverage with one command:

    .\run_tests.ps1

Or directly with pytest:

    pytest -v --cov=library --cov-report=term-missing
