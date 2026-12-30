from datetime import date

import pytest
from sqlalchemy import select

from forecast import forecast_for_all, grow
from models import Item, StockMovement
from sales_history import MonthSales, sales_by_month, sold_out_weeks
from sample_forecasts import build_saved_forecasts


def units(forecast):
    return {month: row.units for month, row in forecast.items()}


def test_white_july_is_last_july_plus_10_percent(session):
    july = forecast_for_all(session)["TB-24-WHT"][date(2027, 7, 1)]
    assert (july.sold_last_year, july.units) == (1152, 1267)


def test_the_year_after_grows_from_the_calculated_forecast(session):
    # The planner raised July 2027 to 1,382, but July 2028 still grows from 1,267
    assert forecast_for_all(session)["TB-24-WHT"][date(2028, 7, 1)].units == 1394


def test_every_item_gets_24_months(session):
    forecasts = forecast_for_all(session)
    assert len(forecasts) == 36
    assert all(list(f)[0] == date(2027, 1, 1) for f in forecasts.values())
    assert all(list(f)[-1] == date(2028, 12, 1) and len(f) == 24 for f in forecasts.values())


def test_coral_and_sage_do_not_grow(session):
    forecasts = forecast_for_all(session)
    for sku in ("TB-24-COR", "TB-12-SGE"):
        july = forecasts[sku][date(2027, 7, 1)]
        assert july.units == july.sold_last_year


def test_sold_out_weeks_are_filled_in(session):
    december = sales_by_month(session)["TB-24-BLK"][date(2026, 12, 1)]
    assert (december.sold, december.counted_days) == (1394, 20)
    assert forecast_for_all(session)["TB-24-BLK"][date(2027, 12, 1)].units == 2377


def test_only_black_24_oz_was_ever_sold_out(session):
    filled_in = [
        (sku, month.month)
        for sku, months in sales_by_month(session).items()
        for month in months.values()
        if month.month.year == 2026 and month.full_month != month.sold
    ]
    assert filled_in == [("TB-24-BLK", date(2026, 12, 1))]


def test_a_week_that_sold_out_partway_is_left_out_whole():
    monday, tuesday, next_monday = date(2026, 6, 1), date(2026, 6, 2), date(2026, 6, 8)
    assert sold_out_weeks([(monday, 10, 0), (tuesday, 0, 0), (next_monday, 10, 50)]) == {monday}


def test_selling_the_last_bottle_is_not_a_sold_out_day():
    assert sold_out_weeks([(date(2026, 6, 7), 10, 0)]) == set()


def test_a_month_with_no_days_to_go_by_is_an_error():
    with pytest.raises(ValueError):
        MonthSales(date(2026, 6, 1)).full_month


def test_the_forecast_stops_at_the_end_date(session):
    navy = units(forecast_for_all(session)["TB-24-NVY"])
    assert navy[date(2027, 10, 1)] == 780
    assert navy[date(2027, 11, 1)] == 726  # 21 of November's 30 days
    assert navy[date(2027, 12, 1)] == navy[date(2028, 7, 1)] == 0


def test_it_matches_the_forecasts_saved_for_january_to_april(session):
    items = {item.sku: item for item in session.scalars(select(Item))}
    forecasts = forecast_for_all(session)
    with session.no_autoflush:
        saved = [(s.item.sku, s.month, s.units) for s in build_saved_forecasts(items)]
        session.expunge_all()
    for sku, month, saved_units in saved:
        if month >= date(2027, 1, 1):
            assert forecasts[sku][month].units == saved_units


def test_a_late_sale_changes_the_forecast(session):
    white = session.scalar(select(Item).where(Item.sku == "TB-24-WHT"))
    session.add(
        StockMovement(
            item=white, moved_on=date(2026, 7, 10), entered_on=date(2027, 1, 4),
            units=-100, type="sold", reason="Test",
        )
    )
    session.flush()
    assert forecast_for_all(session)["TB-24-WHT"][date(2027, 7, 1)].units == 1377


def test_growth_rounds_to_whole_bottles():
    assert [grow(1152, 10), grow(1114, 10), grow(100, 0)] == [1267, 1225, 100]
