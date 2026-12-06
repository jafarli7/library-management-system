# Project Reflection: Library Management System

**Student:** Isa Jafarli  
**Group:** M636i  
**Course:** Modern Software Engineering  
**Date:** 06.12.2026  

## 1. Requirement Problems Discovered Late and Their Cost
Two requirement gaps were only discovered while drawing the sequence diagrams during modelling (Step 3), after `requirements_specification.md` v1.0 was already written:

1. **Borrowing a held copy:** While drawing `UC-02` (Borrow Book), it became clear that a copy placed `HELD` for a `READY` reservation would be blocked by a strict `status == AVAILABLE` rule, preventing the reserving member from ever picking it up.
2. **Duplicate reservations:** Nothing in v1.0 prevented the same member from placing multiple `WAITING` reservations for the same title, which would distort the FIFO queue (`BR-07`).

Fixing both required updating `requirements_specification.md` to v1.1, adding new acceptance criteria (`AC-04.7`, `AC-07.4`), revising `UC-02` and `UC-05`, and regenerating the corresponding sequence diagrams. Discovering these before coding saved rework in `LoanService` and `ReservationService`, showing why modelling before implementation pays off. Later, Change Request `CR-01` (capping overdue fines at `10.00`) resolved Open Issue `OI-04` cleanly because the `FinePolicy` Strategy interface isolated the change to a single new class (`CappedFinePolicy`).

## 2. Deviations Between Design and Implementation
The implementation follows `docs/models.md` closely, with three small, intentional deviations:

1. **Optional `members` and `titles` dependencies in `LoanService` and `ReservationService`:** In `06_class_design.mmd`, `LoanService` did not show direct links to `MemberRepository` or `TitleRepository`. During implementation, optional `members` and `titles` parameters were added so `borrow()`/`reserve()` can reject unknown or inactive member IDs and `ConsoleNotifier.hold_ready()` can display the actual title name rather than a numeric ID.
2. **Barcode generation in `CatalogService.add_title()`:** The design signature `add_title(isbn, name, author, copies)` was implemented to accept either an integer count (generating `{isbn}-001`, `{isbn}-002`, ...) or an explicit list of barcodes, making both the CLI and unit tests simpler.
3. **Lost-copy scope boundary (`DEF-02`):** `CatalogService.mark_lost()` updates `Copy.status` to `LOST` without closing an active `Loan`, keeping `CatalogService` decoupled from `LoanRepository` since `FR-12` is Could-priority.

## 3. What I Would Do Differently Next Time
- **Draw sequence diagrams earlier:** Writing requirements and sketching the main sequence diagrams in parallel would catch edge cases like `HELD` copy pickup before v1.0 is frozen.
- **Define a hold-expiry rule (`OI-01`):** Adding a pickup deadline (for example, 3 days) for `READY` reservations would make the reservation lifecycle complete.
- **Run mutation testing automatically:** Although BVA tests were written for every boundary, running an automated mutation tool on `services/` would give objective proof that no boundary mutant survives.

## 4. Use of AI Tools
An AI assistant was used as a guided engineering collaborator throughout the project: helping structure the requirements specification and MoSCoW priorities, generating Mermaid diagram source syntax, scaffolding Python modules and `pytest` test cases, and checking consistency between documents. All commands, Git commits, branches, GitHub Issues, and test/coverage runs (`pytest --cov=library`) were executed and verified locally on my machine, and I reviewed the resulting artifacts and outputs to ensure they match the requirements and design.
