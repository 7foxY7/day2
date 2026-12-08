import csv
import json
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest

from task3_oop.reporting import (
    CsvFormatter, JsonFormatter, ReportFormatter, ReportWriter, Sale, export_report,
)


@pytest.fixture
def sales() -> list[Sale]:
    return [
        Sale(date(2026, 12, 7), "Книга", 2, Decimal("10.50")),
        Sale(date(2026, 12, 7), "Ручка", 3, Decimal("2.00")),
    ]


def test_sale_revenue(sales) -> None:
    assert sales[0].revenue == Decimal("21.00")


def test_csv_formatter_includes_header_and_revenue(sales) -> None:
    rows = list(csv.DictReader(StringIO(CsvFormatter().format(sales))))
    assert rows[0] == {
        "sold_on": "2026-12-07", "product": "Книга", "quantity": "2",
        "unit_price": "10.50", "revenue": "21.00",
    }
    assert len(rows) == 2


def test_json_formatter_preserves_decimal_as_text(sales) -> None:
    rows = json.loads(JsonFormatter().format(sales))
    assert rows[0]["unit_price"] == "10.50"
    assert rows[0]["revenue"] == "21.00"
    assert rows[0]["product"] == "Книга"


def test_export_report_writes_file(tmp_path: Path, sales) -> None:
    destination = tmp_path / "sales.csv"
    export_report(sales, CsvFormatter(), destination)
    assert "Книга" in destination.read_text(encoding="utf-8")


def test_writer_must_be_used_inside_context(tmp_path: Path) -> None:
    writer = ReportWriter(tmp_path / "report.txt")
    with pytest.raises(RuntimeError, match="внутри with"):
        writer.write("текст")


@pytest.mark.parametrize("quantity", [0, -1])
def test_sale_rejects_non_positive_quantity(quantity: int) -> None:
    with pytest.raises(ValueError, match="Количество"):
        Sale(date(2026, 12, 7), "Книга", quantity, Decimal("10.00"))


@pytest.mark.parametrize("name,price", [("  ", "1.00"), ("Книга", "-0.01")])
def test_sale_rejects_invalid_name_or_price(name: str, price: str) -> None:
    with pytest.raises(ValueError):
        Sale(date(2026, 12, 7), name, 1, Decimal(price))


@pytest.mark.parametrize("fail", [False, True])
def test_writer_closes_file_and_does_not_suppress_errors(tmp_path: Path, fail: bool) -> None:
    writer = ReportWriter(tmp_path / "report.txt")
    error = RuntimeError("сбой записи")
    caught = None
    try:
        with writer:
            handle = writer._file
            writer.write("начало")
            if fail:
                raise error
    except RuntimeError as exc:
        caught = exc
    assert caught is (error if fail else None)
    assert handle.closed
    assert writer._file is None
    with pytest.raises(RuntimeError, match="внутри with"):
        writer.write("после закрытия")


def test_abstract_formatter_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        ReportFormatter()


def test_csv_escapes_special_characters() -> None:
    name = 'Книга, "Python"\nиздание 2'
    sale = Sale(date(2026, 12, 7), name, 1, Decimal("10.00"))
    rows = list(csv.DictReader(StringIO(CsvFormatter().format([sale]))))
    assert rows[0]["product"] == name
