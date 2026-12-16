import re
import sys
from pathlib import Path

import pandas as pd

COLUMNS = ["sale_id", "store_id", "sale_date", "quantity", "unit_price"]

# Feeds may use alternate header names for the same field.
FIELD_ALIASES = {
    "sold_on": "sale_date",
    "units": "quantity",
}


# Unambiguous numeric spellings only: plain numbers, decimal-comma numbers, and
# dot-grouped thousands with a decimal comma. Anything else (e.g. "12.34,50" or
# "1,234.50") is ambiguous between locales and is quarantined rather than guessed.
_PLAIN_PRICE = re.compile(r"^\d+(\.\d+)?$")
_DECIMAL_COMMA_PRICE = re.compile(r"^\d+,\d+$")
_THOUSANDS_COMMA_PRICE = re.compile(r"^\d{1,3}(\.\d{3})+,\d+$")


def _parse_price(value):
    if isinstance(value, bool):
        return float("nan")
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return float("nan")
    text = value.strip()
    if _PLAIN_PRICE.match(text):
        return float(text)
    if _DECIMAL_COMMA_PRICE.match(text):
        return float(text.replace(",", "."))
    if _THOUSANDS_COMMA_PRICE.match(text):
        return float(text.replace(".", "").replace(",", "."))
    return float("nan")


def _load(file):
    frame = pd.read_csv(file).rename(columns=FIELD_ALIASES)
    missing = [column for column in COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"{Path(file).name}: missing columns {missing}")
    frame = frame[COLUMNS].copy()
    frame["source_file"] = Path(file).name
    return frame


def transform(files):
    frames = [_load(file) for file in files]
    if not frames:
        empty = pd.DataFrame(columns=COLUMNS + ["revenue"])
        return empty, pd.DataFrame(columns=["sale_id", "source_file", "reason"])

    sales = pd.concat(frames, ignore_index=True)

    sale_date = pd.to_datetime(sales["sale_date"], format="%Y-%m-%d", errors="coerce")
    quantity = pd.to_numeric(sales["quantity"], errors="coerce")
    unit_price = sales["unit_price"].map(_parse_price)

    # Values that cannot be parsed are quarantined, never repaired or guessed.
    checks = [
        ("invalid_date", sale_date.notna()),
        (
            "invalid_quantity",
            quantity.notna() & (quantity > 0) & (quantity % 1 == 0),
        ),
        ("invalid_unit_price", unit_price.notna()),
    ]

    reason = pd.Series(pd.NA, index=sales.index, dtype="object")
    for label, ok in checks:
        reason = reason.where(ok, reason.fillna(label))
    invalid = reason.notna()

    rejected = sales.loc[invalid, ["sale_id", "source_file"]].copy()
    rejected["reason"] = reason[invalid]
    rejected = rejected.reset_index(drop=True)

    accepted = sales.loc[~invalid].copy()
    accepted["sale_date"] = sale_date[~invalid]
    accepted["quantity"] = quantity[~invalid].astype(int)
    accepted["unit_price"] = unit_price[~invalid].astype(float)
    accepted["revenue"] = (accepted["quantity"] * accepted["unit_price"]).round(2)
    accepted = accepted.drop(columns=["source_file"]).reset_index(drop=True)
    return accepted, rejected


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    batches = sys.argv[1:] or ["incoming"]
    files = [file for batch in batches for file in sorted((root / batch).glob("*.csv"))]
    sales, rejected = transform(files)
    output = root / "output"
    output.mkdir(exist_ok=True)
    sales.to_csv(output / "sales.csv", index=False)
    rejected.to_csv(output / "rejected.csv", index=False)
