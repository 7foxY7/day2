import csv
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path
from typing import TextIO


@dataclass(frozen=True)
class Sale:
    sold_on: date
    product: str
    quantity: int
    unit_price: Decimal

    def __post_init__(self) -> None:
        if not self.product.strip():
            raise ValueError("Название товара не должно быть пустым")
        if self.quantity <= 0:
            raise ValueError("Количество должно быть положительным")
        if self.unit_price < 0:
            raise ValueError("Цена не может быть отрицательной")

    @property
    def revenue(self) -> Decimal:
        return self.unit_price * self.quantity


class ReportFormatter(ABC):
    @abstractmethod
    def format(self, sales: list[Sale]) -> str:
        """Преобразует список продаж в текст отчёта."""
        raise NotImplementedError


class CsvFormatter(ReportFormatter):
    def format(self, sales: list[Sale]) -> str:
        output = StringIO(newline="")
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["sold_on", "product", "quantity", "unit_price", "revenue"])
        for sale in sales:
            writer.writerow([
                sale.sold_on.isoformat(), sale.product, sale.quantity,
                f"{sale.unit_price:.2f}", f"{sale.revenue:.2f}",
            ])
        return output.getvalue()


class JsonFormatter(ReportFormatter):
    def format(self, sales: list[Sale]) -> str:
        rows = [
            {
                "sold_on": sale.sold_on.isoformat(),
                "product": sale.product,
                "quantity": sale.quantity,
                "unit_price": str(sale.unit_price),
                "revenue": str(sale.revenue),
            }
            for sale in sales
        ]
        return json.dumps(rows, ensure_ascii=False, indent=2)


class ReportWriter:
    """Открывает файл при входе в with и закрывает при любом выходе."""
    def __init__(self, path: Path) -> None:
        self.path = path
        self._file: TextIO | None = None

    def __enter__(self) -> "ReportWriter":
        self._file = self.path.open("w", encoding="utf-8", newline="")
        return self

    def write(self, text: str) -> None:
        if self._file is None:
            raise RuntimeError("ReportWriter нужно использовать внутри with")
        self._file.write(text)

    def __exit__(self, exc_type, exc_value, traceback) -> bool:
        if self._file is not None:
            self._file.close()
            self._file = None
        return False


def export_report(sales: list[Sale], formatter: ReportFormatter, path: Path) -> None:
    content = formatter.format(sales)
    with ReportWriter(path) as report:
        report.write(content)


if __name__ == "__main__":
    sales = [Sale(date(2026, 12, 7), "Книга", 2, Decimal("10.50"))]
    directory = Path(__file__).parent
    export_report(sales, CsvFormatter(), directory / "sales.csv")
    export_report(sales, JsonFormatter(), directory / "sales.json")
    print("Созданы sales.csv и sales.json. Выручка: 21.00")
