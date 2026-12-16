
from pathlib import Path

from pipeline import transform


def test_comma_decimal_prices():
    feed = Path(__file__).parent / "next_batch" / "central.csv"
    sales, rejected = transform([feed])
    assert sales["sale_id"].tolist() == ["C500", "C501"]
    assert sales["unit_price"].tolist() == [12.50, 1234.50]
    assert sales["revenue"].tolist() == [25.00, 1234.50]
    assert rejected[["sale_id", "source_file", "reason"]].values.tolist() == [
        ["C502", "central.csv", "invalid_unit_price"],
        ["C503", "central.csv", "invalid_unit_price"]
    ]
