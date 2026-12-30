from datetime import date

import pytest
from sqlalchemy import func, select

from below_zero import days_below_zero
from models import PurchaseOrder, StockMovement
from movements import BelowZero, receive_order, record_adjustment, record_sale
from on_hand import on_hand

TODAY = date(2027, 1, 4)


def count_movements(session):
    return session.scalar(select(func.count()).select_from(StockMovement))


def test_a_late_sale_changes_its_own_day_and_every_day_after(session):
    record_sale(session, "TB-24-WHT", 10, date(2026, 12, 30), "Sale recorded late")
    assert on_hand(session, "TB-24-WHT", date(2026, 12, 29)) == 1759
    assert on_hand(session, "TB-24-WHT", date(2026, 12, 31)) == 1664
    assert on_hand(session, "TB-24-WHT") == 1590


def test_an_adjustment_can_go_up_or_down(session):
    record_adjustment(session, "TB-24-WHT", 8, TODAY, "Found on another shelf")
    record_adjustment(session, "TB-24-WHT", -5, TODAY, "Damaged")
    assert on_hand(session, "TB-24-WHT") == 1603


def test_selling_the_last_bottle_is_fine(session):
    record_sale(session, "TB-24-WHT", 1600, TODAY, "Big order")
    assert on_hand(session, "TB-24-WHT") == 0


def test_below_zero_is_refused_and_nothing_is_added(session):
    before = count_movements(session)
    with pytest.raises(BelowZero) as warning:
        record_sale(session, "TB-24-WHT", 1601, TODAY, "Big order")
    assert (warning.value.day, warning.value.units) == (TODAY, -1)
    assert count_movements(session) == before


def test_a_past_sale_is_refused_even_when_today_stays_above_zero(session):
    # Navy 64 oz has 1,600 today, but was down to 333 on May 24, the day before a PO arrived
    with pytest.raises(BelowZero) as warning:
        record_sale(session, "TB-64-NVY", 334, date(2026, 5, 1), "Sale recorded late")
    assert (warning.value.day, warning.value.units) == (date(2026, 5, 24), -1)


def test_a_confirmed_movement_goes_through_and_is_easy_to_find(session):
    assert days_below_zero(session) == []
    movement = record_sale(session, "TB-24-BLK", 5, TODAY, "Shipped", confirmed=True)
    assert movement.reason == "Shipped (below zero, confirmed)"
    assert days_below_zero(session) == [("TB-24-BLK", TODAY, -5)]


def test_confirming_a_normal_movement_adds_no_mark(session):
    movement = record_sale(session, "TB-24-WHT", 5, TODAY, "Shipped", confirmed=True)
    assert movement.reason == "Shipped"


def test_receiving_a_po_adds_stock_and_fills_in_its_arrival(session):
    receive_order(session, "PO-1051", TODAY)
    order = session.scalar(select(PurchaseOrder).where(PurchaseOrder.po_number == "PO-1051"))
    assert order.actual_arrival == TODAY
    assert order.current_arrival == date(2027, 1, 25)  # the promise is kept as it was
    assert on_hand(session, "TB-24-BLK") == 5000


def test_a_po_can_only_be_received_once(session):
    receive_order(session, "PO-1051", TODAY)
    with pytest.raises(ValueError, match="already arrived"):
        receive_order(session, "PO-1051", TODAY)


@pytest.mark.parametrize(
    "sku, units, day, reason",
    [
        ("TB-24-WHT", 10, TODAY, "  "),  # no reason
        ("TB-24-WHT", 0, TODAY, "Sale"),
        ("TB-24-WHT", -10, TODAY, "Sale"),  # the app adds the minus sign
        ("TB-24-WHT", 10, date(2027, 1, 5), "Sale"),  # tomorrow
        ("TB-24-PINK", 10, TODAY, "Sale"),  # no such item
    ],
)
def test_a_bad_sale_is_refused(session, sku, units, day, reason):
    before = count_movements(session)
    with pytest.raises(ValueError):
        record_sale(session, sku, units, day, reason)
    assert count_movements(session) == before
