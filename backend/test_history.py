from datetime import date

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from models import StockMovement
from movements import record_adjustment, record_sale
from on_hand import on_hand

JAN_3 = date(2027, 1, 3)
TODAY = date(2027, 1, 4)


@pytest.mark.parametrize(
    "command",
    [
        "UPDATE stock_movements SET units = units - 1 WHERE type = 'sold'",
        "DELETE FROM stock_movements WHERE type = 'sold'",
        "TRUNCATE stock_movements",
        "UPDATE forecast_changes SET new_units = 1",
        "DELETE FROM forecast_changes",
    ],
)
def test_the_database_refuses_to_change_history(session, command):
    with pytest.raises(DBAPIError, match="can't be changed or deleted"):
        session.execute(text(command))


def test_a_late_entry_keeps_both_dates(session):
    movement = record_sale(session, "TB-24-WHT", 10, date(2026, 12, 30), "Sale recorded late")
    assert (movement.moved_on, movement.entered_on) == (date(2026, 12, 30), TODAY)


def test_a_missed_count_is_fixed_with_a_new_row(session):
    record_sale(session, "TB-24-BLK", 5, JAN_3, "Shipped", confirmed=True)
    assert on_hand(session, "TB-24-BLK", JAN_3) == -5
    fix = record_adjustment(session, "TB-24-BLK", 20, JAN_3, "Count missed 20")
    assert on_hand(session, "TB-24-BLK", JAN_3) == 15
    assert (fix.moved_on, fix.entered_on) == (JAN_3, TODAY)


def test_a_movement_cannot_be_entered_before_it_happened(session):
    old = session.scalars(select(StockMovement).limit(1)).one()
    session.add(
        StockMovement(
            item_id=old.item_id, moved_on=TODAY, entered_on=JAN_3, units=1, type="adjusted", reason="Test"
        )
    )
    with pytest.raises(IntegrityError, match="entered_on_or_after_it_happened"):
        session.flush()


def test_the_sample_has_two_late_entries(session):
    late = session.scalars(select(StockMovement).where(StockMovement.entered_on > StockMovement.moved_on))
    assert sorted(movement.reason for movement in late) == ["Count found one more", "Sale recorded late"]
