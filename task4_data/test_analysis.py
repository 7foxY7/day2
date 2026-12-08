import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

from task4_data.analyze_sales import INPUT_FILE, load_sales, summarize


def test_source_totals_and_analysis_agree() -> None:
    # Независимый расчёт стандартной библиотекой, без NumPy/Pandas и float.
    by_day = defaultdict(lambda: Decimal("0"))
    by_region = defaultdict(lambda: Decimal("0"))
    with INPUT_FILE.open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    for row in rows:
        revenue = int(row["units"]) * Decimal(row["unit_price"])
        by_day[row["date"]] += revenue
        by_region[row["region"]] += revenue
    assert len(rows) == 12
    assert sum(by_day.values()) == Decimal("276.75")
    assert dict(by_region) == {
        "North": Decimal("124.00"), "South": Decimal("104.00"), "West": Decimal("48.75"),
    }
    assert dict(by_day) == {
        "2026-12-01": Decimal("41.00"), "2026-12-02": Decimal("31.50"),
        "2026-12-03": Decimal("31.75"), "2026-12-04": Decimal("57.75"),
        "2026-12-05": Decimal("54.00"), "2026-12-06": Decimal("60.75"),
    }
    assert max(by_day, key=by_day.get) == "2026-12-06"
    tables = summarize(load_sales(INPUT_FILE))
    for row in tables["daily_summary"].itertuples():
        assert Decimal(str(row.revenue)) == by_day[row.date.strftime("%Y-%m-%d")]
    for row in tables["region_summary"].itertuples():
        assert Decimal(str(row.revenue)) == by_region[row.region]


def test_filters_pivot_and_best_product() -> None:
    tables = summarize(load_sales(INPUT_FILE))
    assert tables["north_large_orders"]["order_id"].tolist() == [1001, 1003, 1009, 1012]
    assert tables["book_sales"]["order_id"].tolist() == [1001, 1004, 1008, 1009]
    best = tables["product_summary"].iloc[0]
    assert best["product"] == "Book"
    assert best["revenue"] == 105.0
    assert tables["revenue_pivot"].to_numpy().sum() == 276.75
    # В исходных данных все девять сочетаний региона и товара присутствуют.
    pd.testing.assert_frame_equal(tables["revenue_pivot"], tables["revenue_pivot_without_fill"])


def test_pivot_fills_missing_combination() -> None:
    sales = load_sales(INPUT_FILE)
    subset = sales.loc[~((sales["region"] == "West") & (sales["product"] == "Book"))]
    tables = summarize(subset)
    assert tables["revenue_pivot"].loc["West", "Book"] == 0
    assert pd.isna(tables["revenue_pivot_without_fill"].loc["West", "Book"])


@pytest.mark.parametrize("content", ["", "order_id,date,region,product,units,unit_price\n"])
def test_empty_csv_is_rejected(tmp_path: Path, content: str) -> None:
    source = tmp_path / "empty.csv"
    source.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="CSV пуст"):
        load_sales(source)
