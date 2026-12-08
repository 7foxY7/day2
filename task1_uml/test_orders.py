from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from task1_uml.orders import Order, OrderItem, Product


def test_order_total_is_sum_of_line_totals() -> None:
    order = Order(100)
    order.add_item(OrderItem(Product(1, "Python", Decimal("12.50")), 2))
    order.add_item(OrderItem(Product(2, "Ручка", Decimal("2.00")), 3))
    assert order.total == Decimal("31.00")


def test_empty_order_total_is_zero() -> None:
    assert Order(101).total == Decimal("0")


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_item_rejects_non_positive_quantity(quantity: int) -> None:
    with pytest.raises(ValueError, match="Количество"):
        OrderItem(Product(1, "Книга", Decimal("10.00")), quantity)


def test_product_rejects_negative_price() -> None:
    with pytest.raises(ValueError, match="Цена"):
        Product(1, "Книга", Decimal("-0.01"))


def test_total_updates_after_adding_item_and_orders_have_separate_lists() -> None:
    first, second = Order(1), Order(2)
    first.add_item(OrderItem(Product(1, "Книга", Decimal("10.50")), 2))
    assert first.total == Decimal("21.00")
    assert second.items == []
    assert second.total == Decimal("0")


@pytest.mark.parametrize("product_id,name", [(0, "Книга"), (-1, "Книга"), (1, "  ")])
def test_invalid_product(product_id: int, name: str) -> None:
    with pytest.raises(ValueError):
        Product(product_id, name, Decimal("10.00"))


@pytest.mark.parametrize("order_id", [0, -1])
def test_invalid_order_id(order_id: int) -> None:
    with pytest.raises(ValueError, match="order_id"):
        Order(order_id)


def test_product_and_item_are_immutable() -> None:
    product = Product(1, "Книга", Decimal("10.00"))
    item = OrderItem(product, 2)
    with pytest.raises(FrozenInstanceError):
        product.name = "Другая книга"
    with pytest.raises(FrozenInstanceError):
        item.quantity = 3
