from datetime import date

import pytest

from sample_data import build_items, build_suppliers
from sample_forecasts import build_forecast_changes, build_saved_forecasts
from sample_movements import month_sales

TODAY = date(2027, 1, 4)


@pytest.fixture(scope="module")
def items():
    supplier_a, _, supplier_c = build_suppliers()
    return {item.sku: item for item in build_items(supplier_a, supplier_c)}


@pytest.fixture(scope="module")
def forecasts(items):
    return build_saved_forecasts(items)


def test_every_item_has_7_months_saved(forecasts):
    assert len(forecasts) == 36 * 7
    assert len({(f.item.sku, f.month) for f in forecasts}) == 36 * 7


def test_nothing_was_saved_in_the_future(forecasts):
    assert max(f.saved_on for f in forecasts) == date(2026, 12, 31)
    assert all(f.saved_on < TODAY for f in forecasts)


def test_white_forecasts_match_the_plan(forecasts):
    white = [f.units for f in forecasts if f.item.sku == "TB-24-WHT" and f.month.year == 2026]
    assert white == [680, 960, 1120]


def test_only_sage_24_oz_missed_the_same_way_3_months_in_a_row(forecasts, items):
    flagged = []
    for sku, item in items.items():
        past = [f for f in forecasts if f.item is item and f.month.year == 2026]
        too_high = [f.units > month_sales(sku, item.plan, 2026, f.month.month) for f in past]
        too_low = [f.units < month_sales(sku, item.plan, 2026, f.month.month) for f in past]
        if all(too_high) or all(too_low):
            flagged.append(sku)
    assert flagged == ["TB-24-SGE"]


def test_the_july_change_matches_the_plan(items):
    (change,) = build_forecast_changes(items)
    assert (change.item.sku, change.month) == ("TB-24-WHT", date(2027, 7, 1))
    assert (change.old_units, change.new_units) == (1267, 1382)
