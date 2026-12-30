from datetime import date

import pytest
from sqlalchemy import select

from models import Item, StockMovement
from on_hand import on_hand, on_hand_for_all


def test_on_hand_matches_the_plan(session):
    plan = {"TB-24-BLK": 0, "TB-24-WHT": 1600, "TB-24-NVY": 4000, "TB-24-STN": 3600, "TB-20-STN": 2200}
    assert {sku: on_hand(session, sku) for sku in plan} == plan


def test_all_36_items_add_up_to_96400(session):
    stock = on_hand_for_all(session)
    assert len(stock) == 36
    assert sum(stock.values()) == 96400


def test_one_item_and_the_full_list_agree(session):
    day = date(2026, 7, 31)
    assert all(on_hand(session, sku, day) == units for sku, units in on_hand_for_all(session, day).items())


def test_a_past_date_ignores_later_movements(session):
    assert on_hand(session, "TB-24-WHT", date(2026, 12, 31)) == 1674


def test_a_movement_counts_on_its_own_day(session):
    white = session.scalar(select(Item).where(Item.sku == "TB-24-WHT"))
    today = date(2027, 1, 4)
    session.add(
        StockMovement(item=white, moved_on=today, entered_on=today, units=-100, type="sold", reason="Test")
    )
    session.flush()
    assert on_hand(session, "TB-24-WHT", date(2027, 1, 3)) == 1600
    assert on_hand(session, "TB-24-WHT", date(2027, 1, 4)) == 1500


def test_an_item_with_no_movements_shows_zero(session):
    before_the_first_count = on_hand_for_all(session, date(2025, 12, 31))
    assert len(before_the_first_count) == 36
    assert set(before_the_first_count.values()) == {0}


def test_an_unknown_sku_is_an_error_not_zero(session):
    with pytest.raises(ValueError):
        on_hand(session, "TB-24-PINK")
