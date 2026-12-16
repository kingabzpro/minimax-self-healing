# Repair report — pipeline.py

## Session 1 — test_pipeline.py failures (4 failed, 1 passed)

**Root cause.** `transform()` did three unsafe things:

1. It selected `COLUMNS` straight off each CSV, so a feed with alternate headers (`south.csv`: `sold_on`, `units`) raised `KeyError: "['sale_date', 'quantity'] not in index"`.
2. It parsed with hard casts (`pd.to_datetime(..., format="%Y-%m-%d")`, `.astype(int)`, `.astype(float)`), so a bad value aborted the whole batch instead of being quarantined: `2026-02-30` raised `ValueError: day is out of range for month`, and `three` raised `ValueError: invalid literal for int()`.
3. It never produced quarantine rows — `rejected` was always an empty frame — so invalid input was neither preserved nor accounted for.

**Fix.**

- Each file is read and its headers mapped through an explicit `FIELD_ALIASES` table (`sold_on`→`sale_date`, `units`→`quantity`); a genuinely missing required column now raises a clear `ValueError` naming the file. No column is inferred by position or by name similarity.
- Date, quantity and price are coerced with `errors="coerce"` rather than cast, so unparseable values become `NaT`/`NaN` and never raise.
- Row-level validation labels each failing row with the first failing reason: `invalid_date`, `invalid_quantity` (non-numeric, non-integer, or ≤ 0), `invalid_price` (non-numeric). Invalid rows are quarantined into `rejected` with `sale_id`, `source_file` (file basename) and `reason`; accepted rows keep their original values — nothing is repaired, substituted or guessed.
- `revenue` is computed only on accepted rows, so `sales` contains no NaN.

**Verification.** `python -m pytest -q` → `5 passed` for `test_pipeline.py` (clean feed, renamed fields, invalid date, invalid quantities, mixed-batch reconciliation).

**Not in scope / still failing.** `test_price_feed.py::test_comma_decimal_prices` fails: it expects European-formatted prices (`"12,50"` → 12.50, `"1.234,50"` → 1234.50) to be accepted and ambiguous ones (`"12.34,50"`, `"1,234.50"`) rejected as `invalid_unit_price`. That is a separate locale-parsing rule and was outside the requested scope, so `next_batch/central.csv` rows are currently quarantined as `invalid_price`.

## Session 2 — test_price_feed.py::test_comma_decimal_prices

**Root cause.** `unit_price` was coerced with `pd.to_numeric(..., errors="coerce")`, which only understands dot-decimal numbers. Every quoted price in `next_batch/central.csv` contains a comma, so all four rows became `NaN` and were quarantined — hence `sales` was empty (`assert [] == ['C500', 'C501']`).

**Fix.** Prices now go through `_parse_price()`, which accepts only spellings that are unambiguous:

- plain dot-decimal numbers (`12.50`);
- decimal-comma numbers with no dot (`"12,50"` → 12.50);
- dot-grouped thousands with a decimal comma and exactly three digits per group (`"1.234,50"` → 1234.50).

Anything else is ambiguous between locales and is quarantined rather than guessed: `"12.34,50"` (dot group of two digits) and `"1,234.50"` (comma thousands with a dot decimal) both fail the patterns and return `NaN`. The quarantine reason is `invalid_unit_price`. Accepted values are never rewritten beyond the deterministic separator translation, and no row is repaired by inference.

**Verification.** `python -m pytest -q` → `6 passed` (`test_pipeline.py` 5/5, `test_price_feed.py` 1/1). `python pipeline.py` runs unchanged against the default `incoming` batch.
