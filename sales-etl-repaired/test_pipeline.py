from pathlib import Path

import pytest

from pipeline import transform

FEEDS = Path(__file__).parent / "incoming"


def test_clean_feed():
    sales, rejected = transform([FEEDS / "north.csv"])
    assert sales["sale_id"].tolist() == ["N100", "N101"]
    assert sales["revenue"].tolist() == [25.00, 8.00]
    assert rejected.empty


def test_renamed_fields():
    sales, rejected = transform([FEEDS / "south.csv"])
    assert sales["sale_date"].astype(str).tolist() == ["2026-08-17", "2026-08-17"]
    assert sales["quantity"].tolist() == [3, 1]
    assert sales["revenue"].tolist() == [15.00, 17.25]
    assert rejected.empty


def test_invalid_date_is_quarantined():
    sales, rejected = transform([FEEDS / "east.csv"])
    assert sales["sale_id"].tolist() == ["E300"]
    assert rejected[["sale_id", "source_file", "reason"]].values.tolist() == [
        ["E301", "east.csv", "invalid_date"]
    ]


def test_invalid_quantities_are_quarantined():
    sales, rejected = transform([FEEDS / "west.csv"])
    assert sales["sale_id"].tolist() == ["W400"]
    assert rejected["sale_id"].tolist() == ["W401", "W402", "W403"]
    assert set(rejected["source_file"]) == {"west.csv"}
    assert set(rejected["reason"]) == {"invalid_quantity"}


def test_mixed_batch_reconciles():
    files = [FEEDS / f"{store}.csv" for store in ("north", "south", "east", "west")]
    sales, rejected = transform(files)
    assert set(sales["sale_id"]) == {"N100", "N101", "S200", "S201", "E300", "W400"}
    assert len(sales) + len(rejected) == 10
    assert sales["sale_id"].is_unique
    assert not sales.isna().any().any()
    assert sales["revenue"].sum() == pytest.approx(90.00)
