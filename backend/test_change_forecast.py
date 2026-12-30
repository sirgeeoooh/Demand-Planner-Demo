from datetime import date

import pytest
from sqlalchemy import func, select

from change_forecast import change_forecast
from forecast import forecast_for_all
from models import ForecastChange

WHITE = "TB-24-WHT"
JULY = date(2027, 7, 1)


def test_a_change_replaces_the_calculated_number(session):
    change_forecast(session, WHITE, JULY, 1382, "White is picking up")
    july = forecast_for_all(session)[WHITE][JULY]
    assert (july.calculated, july.units, july.change.reason) == (1267, 1382, "White is picking up")


def test_only_that_item_and_month_change(session):
    before = forecast_for_all(session)
    change_forecast(session, WHITE, JULY, 1382, "White is picking up")
    after = forecast_for_all(session)
    different = [
        (sku, month) for sku in after for month in after[sku] if after[sku][month].units != before[sku][month].units
    ]
    assert different == [(WHITE, JULY)]  # so July 2028 still grows from the original


def test_the_latest_change_wins_and_the_first_is_kept(session):
    first = change_forecast(session, WHITE, JULY, 1382, "White is picking up")
    second = change_forecast(session, WHITE, JULY, 1300, "It slowed down again")
    assert (first.old_units, second.old_units) == (1267, 1382)
    assert forecast_for_all(session)[WHITE][JULY].units == 1300
    assert session.scalar(select(func.count()).select_from(ForecastChange)) == 2


def test_a_month_can_go_back_to_the_calculated_number(session):
    change_forecast(session, WHITE, JULY, 1382, "White is picking up")
    change_forecast(session, WHITE, JULY, 1267, "It was a mistake")
    assert forecast_for_all(session)[WHITE][JULY].units == 1267


def test_this_month_can_still_be_changed(session):
    assert change_forecast(session, WHITE, date(2027, 1, 1), 700, "Slow start").old_units == 682


@pytest.mark.parametrize(
    "sku, month, units, reason, problem",
    [
        (WHITE, JULY, 1382, "  ", "needs a reason"),
        (WHITE, JULY, -1, "Test", "below zero"),
        (WHITE, JULY, 1267, "Test", "already 1,267"),
        (WHITE, date(2026, 12, 1), 1000, "Test", "already over"),
        (WHITE, date(2029, 1, 1), 1000, "Test", "only goes up to December 2028"),
        ("TB-24-NVY", date(2027, 12, 1), 500, "Test", "ends on 2027-11-22"),
        ("TB-24-PINK", JULY, 500, "Test", "no item"),
    ],
)
def test_changes_that_are_refused(session, sku, month, units, reason, problem):
    with pytest.raises(ValueError, match=problem):
        change_forecast(session, sku, month, units, reason)
    assert session.scalar(select(func.count()).select_from(ForecastChange)) == 0
