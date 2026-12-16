import sys
from pathlib import Path

import pandas as pd

COLUMNS = ["sale_id", "store_id", "sale_date", "quantity", "unit_price"]


def transform(files):
    frames = [pd.read_csv(file)[COLUMNS] for file in files]
    sales = pd.concat(frames, ignore_index=True)
    sales["sale_date"] = pd.to_datetime(sales["sale_date"], format="%Y-%m-%d")
    sales["quantity"] = sales["quantity"].astype(int)
    sales["unit_price"] = sales["unit_price"].astype(float)
    sales["revenue"] = (sales["quantity"] * sales["unit_price"]).round(2)
    rejected = pd.DataFrame(columns=["sale_id", "source_file", "reason"])
    return sales, rejected


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    batches = sys.argv[1:] or ["incoming"]
    files = [file for batch in batches for file in sorted((root / batch).glob("*.csv"))]
    sales, rejected = transform(files)
    output = root / "output"
    output.mkdir(exist_ok=True)
    sales.to_csv(output / "sales.csv", index=False)
    rejected.to_csv(output / "rejected.csv", index=False)
