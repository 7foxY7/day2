from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent
INPUT_FILE = DATA_DIR / "sales.csv"


def load_sales(path: Path) -> pd.DataFrame:
    """Читает данные и проверяет пустой CSV до построения графиков."""
    try:
        sales = pd.read_csv(path, parse_dates=["date"])
    except pd.errors.EmptyDataError as error:
        raise ValueError("CSV пуст: нет продаж для анализа") from error
    if sales.empty:
        raise ValueError("CSV пуст: нет продаж для анализа")
    units = sales["units"].to_numpy(dtype=np.int64)
    prices = sales["unit_price"].to_numpy(dtype=np.float64)
    sales["revenue"] = np.round(units * prices, 2)
    return sales


def summarize(sales: pd.DataFrame) -> dict[str, pd.DataFrame]:
    by_region = (
        sales.groupby("region", as_index=False)
        .agg(order_count=("order_id", "count"), units_sold=("units", "sum"),
             revenue=("revenue", "sum"))
        .sort_values("revenue", ascending=False)
    )
    pivot = pd.pivot_table(
        sales, index="region", columns="product", values="revenue",
        aggfunc="sum", fill_value=0,
    )
    pivot_without_fill = pd.pivot_table(
        sales, index="region", columns="product", values="revenue", aggfunc="sum",
    )
    return {
        "region_summary": by_region,
        "revenue_pivot": pivot,
        "revenue_pivot_without_fill": pivot_without_fill,
        "daily_summary": sales.groupby("date", as_index=False)["revenue"].sum(),
        "product_summary": (
            sales.groupby("product", as_index=False)["revenue"].sum()
            .sort_values("revenue", ascending=False)
        ),
        "north_large_orders": sales.loc[
            (sales["region"] == "North") & (sales["revenue"] >= 20)
        ],
        "book_sales": sales.loc[sales["product"] == "Book"],
    }


def save_charts(tables: dict[str, pd.DataFrame], directory: Path) -> None:
    by_region = tables["region_summary"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(by_region["region"], by_region["revenue"], color="#28736A", width=0.6)
    ax.bar_label(bars, fmt="%.2f", padding=4)
    ax.set(title="Выручка по регионам", xlabel="Регион", ylabel="Выручка, усл. ед.")
    ax.set_ylim(0, by_region["revenue"].max() * 1.18)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(directory / "revenue_by_region.png", dpi=150)
    plt.close(fig)

    daily = tables["daily_summary"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(daily["date"], daily["revenue"], marker="o", color="#B85F24")
    for row in daily.itertuples():
        ax.annotate(f"{row.revenue:.2f}", (row.date, row.revenue),
                    xytext=(0, 9), textcoords="offset points", ha="center")
    ax.set(title="Выручка по дням · декабрь 2026", xlabel="Дата", ylabel="Выручка, усл. ед.")
    ax.set_ylim(0, daily["revenue"].max() * 1.2)
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(directory / "daily_revenue.png", dpi=150)
    plt.close(fig)


def main() -> None:
    try:
        sales = load_sales(INPUT_FILE)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    tables = summarize(sales)
    print("Первые строки с выручкой:\n", sales.head(), "\n")
    print("Заказы North с выручкой не менее 20:\n",
          tables["north_large_orders"][["order_id", "product", "revenue"]], "\n")
    print("Итоги по регионам:\n", tables["region_summary"], "\n")
    print("Сводная таблица:\n", tables["revenue_pivot"], "\n")
    print("Продажи Book:\n", tables["book_sales"], "\n")
    print("Итоги по товарам:\n", tables["product_summary"], "\n")
    print("Итоги по дням:\n", tables["daily_summary"], "\n")
    for name, table in tables.items():
        table.to_csv(DATA_DIR / f"{name}.csv", index=name.startswith("revenue_pivot"),
                     float_format="%.2f", date_format="%Y-%m-%d")
    save_charts(tables, DATA_DIR)
    best_day = tables["daily_summary"].loc[tables["daily_summary"]["revenue"].idxmax()]
    print(f"Строк в исходных данных: {len(sales)}")
    print(f"Общая выручка: {sales['revenue'].sum():.2f}")
    print(f"Максимум за день: {best_day['revenue']:.2f}, дата {best_day['date']:%Y-%m-%d}")
    print("Сохранены сводные CSV и два PNG-графика.")


if __name__ == "__main__":
    main()
