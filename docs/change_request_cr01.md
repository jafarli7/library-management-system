# Change Request CR-01: Cap Overdue Fine at 10.00

**Date:** 06.12.2026  
**Requested Change:** Cap the overdue fine at `10.00` per loan (resolves Open Issue `OI-04`).

## 1. Impact Analysis
| Artifact | Impact | Action Taken |
|---|---|---|
| Business Rule `BR-05` | Fine is `0.50`/day, previously uncapped | Updated `BR-05` to cap at `10.00` per loan |
| Requirement `FR-10` | Calculate overdue fine on return | Updated `FR-10` acceptance criteria for 20 vs 21 days |
| `Rules` (`src/library/rules.py`) | Needs configurable cap | Added `max_fine: Decimal = Decimal("10.00")` |
| `FinePolicy` (`src/library/policies.py`) | Strategy pattern allows extension without modifying `FineService` | Added `CappedFinePolicy(rate, cap)` |
| `CLI` (`src/library/cli.py`) | Composition root selects fine policy | Switched from `FlatRateFinePolicy` to `CappedFinePolicy` |
| `FineService` (`src/library/services/fine.py`) | Depends only on `FinePolicy` interface | **No change required** |
| Tests (`tests/test_cr01_capped_fine.py`) | Need BVA tests around `10.00` cap (`20 * 0.50 = 10.00`) | Added tests for 19, 20, 21, and 50 days overdue |
| Traceability Matrix | Must link `FR-10` / `CR-01` to new class and tests | Updated in `docs/traceability_matrix.md` |
