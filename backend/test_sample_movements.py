from collections import defaultdict
from datetime import date

import pytest

from sample_data import build_items, build_suppliers
from sample_movements import ITEMS, build_movements
from sample_orders import build_orders


@pytest.fixture(scope="module")
def movements():
    supplier_a, _, supplier_c = build_suppliers()
    items = {item.sku: item for item in build_items(supplier_a, supplier_c)}
    return build_movements(items, build_orders(items))


def units(movements, sku, before=date(2027, 1, 4)):
    return sum(m.units for m in movements if m.item.sku == sku and m.moved_on < before)


def test_all_movements_add_up_to_96400_on_hand(movements):
    assert len(ITEMS) == 36
    assert sum(m.units for m in movements) == 96400


def test_on_hand_matches_the_plan(movements):
    plan = {"TB-24-BLK": 0, "TB-24-WHT": 1600, "TB-24-NVY": 4000, "TB-24-STN": 3600, "TB-20-STN": 2200}
    assert {sku: units(movements, sku) for sku in plan} == plan


def test_white_sales_match_the_plan(movements):
    def sold(month):
        return -sum(
            m.units
            for m in movements
            if m.item.sku == "TB-24-WHT" and m.type == "sold" and (m.moved_on.year, m.moved_on.month) == (2026, month)
        )

    assert [sold(10), sold(11), sold(12)] == [709, 943, 1063]
    assert round(sold(7) * 1.10) == 1267  # the plan's forecast for July 2027


def test_stock_never_goes_below_zero(movements):
    by_item_and_day = defaultdict(lambda: defaultdict(int))
    for m in movements:
        by_item_and_day[m.item.sku][m.moved_on] += m.units
    for sku, days in by_item_and_day.items():
        stock = 0
        for day in sorted(days):
            stock += days[day]
            assert stock >= 0, f"{sku} is below zero on {day}"


def test_black_24_oz_is_sold_out_from_december_21(movements):
    assert units(movements, "TB-24-BLK", before=date(2026, 12, 20)) > 0
    assert units(movements, "TB-24-BLK", before=date(2026, 12, 21)) == 0


def test_every_arrived_order_was_received_in_full(movements):
    received = [m for m in movements if m.type == "received"]
    assert all(m.units == m.purchase_order.units for m in received)
    assert all(m.moved_on == m.purchase_order.actual_arrival for m in received)


def test_orders_meet_the_supplier_minimum():
    supplier_a, _, supplier_c = build_suppliers()
    items = {item.sku: item for item in build_items(supplier_a, supplier_c)}
    for order in build_orders(items):
        assert order.units >= 3000
