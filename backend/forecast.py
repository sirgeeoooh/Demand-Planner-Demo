"""Calculates the monthly forecast from last year's sales, then applies the planner's changes.
Nothing here is ever saved.

python forecast.py               all 36 items, 2027
python forecast.py 2028          all 36 items, 2028
python forecast.py TB-24-WHT     one item, 24 months, showing how each number was made
"""

import sys
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from db import get_engine
from models import ForecastChange, Item
from on_hand import DEMO_DATE
from sales_history import month_length, sales_by_month

MONTHS_AHEAD = 24
GROWTH_PERCENT = {"core": 10, "seasonal": 0, "running out": 0}


@dataclass
class ForecastMonth:
    month: date
    sold_last_year: int | None  # empty when last year is itself a forecast
    last_year: float  # what the forecast grows from, with sold-out weeks filled in
    growth_percent: int
    calculated: int  # what the rules give
    change: ForecastChange | None = None  # the planner's latest change to this month, if any

    @property
    def units(self):
        """The forecast to use: the planner's number if there is one, otherwise the calculated one."""
        return self.change.new_units if self.change else self.calculated


def months_ahead(today):
    """This month and the 23 after it, each as the first day of the month."""
    start = today.year * 12 + today.month - 1
    return [date(n // 12, n % 12 + 1, 1) for n in range(start, start + MONTHS_AHEAD)]


def grow(units, percent):
    """Adds growth and rounds to a whole bottle, the same way the saved forecasts were rounded."""
    return round(units * (1 + percent / 100))


def share_before_end(month, end_date):
    """How much of the month the item is still sold: 1 is all of it. The end date is the first day without it."""
    if end_date is None:
        return 1
    days_sold = (end_date - month).days
    return min(max(days_sold / month_length(month), 0), 1)


def latest_changes(session, today=DEMO_DATE):
    """Gives {(item id, month): ForecastChange}, keeping only the newest change to each month."""
    query = select(ForecastChange).where(ForecastChange.changed_on <= today).order_by(ForecastChange.id)
    # Oldest first, so a newer change to the same month replaces the one before it
    return {(change.item_id, change.month): change for change in session.scalars(query)}


def forecast_item(item, sales, changes, today=DEMO_DATE):
    """Gives {month: ForecastMonth} for one item.

    sales is that item's {month: MonthSales}, and changes comes from latest_changes.
    """
    growth = GROWTH_PERCENT[item.plan]
    # Calculated numbers before the end date cuts anything. The next year builds on these,
    # so a month the planner changed doesn't carry into the year after.
    whole_months = {}
    forecast = {}
    for month in months_ahead(today):
        year_before = month.replace(year=month.year - 1)
        if year_before in whole_months:
            sold = None
            last_year = whole_months[year_before]
        elif year_before in sales:
            sold = sales[year_before].sold
            last_year = sales[year_before].full_month
        else:
            raise ValueError(f"{item.sku} has no sales in {year_before:%B %Y} to forecast from.")

        whole_months[month] = grow(last_year, growth)
        calculated = round(whole_months[month] * share_before_end(month, item.end_date))
        forecast[month] = ForecastMonth(
            month, sold, last_year, growth, calculated, changes.get((item.id, month))
        )
    return forecast


def forecast_for_all(session, today=DEMO_DATE):
    """Gives {SKU: {month: ForecastMonth}} for every item."""
    history = sales_by_month(session, today)
    changes = latest_changes(session, today)
    items = session.scalars(select(Item).order_by(Item.id))
    return {item.sku: forecast_item(item, history.get(item.sku, {}), changes, today) for item in items}


def print_item(sku, forecast):
    print(f"Forecast for {sku}")
    print(f"{'Month':<10}{'Sold last year':>16}{'Grows from':>12}{'Growth':>8}{'Calculated':>12}{'Forecast':>10}")
    for row in forecast.values():
        sold = "(forecast)" if row.sold_last_year is None else f"{row.sold_last_year:,}"
        print(
            f"{row.month:%b %Y}  {sold:>16}{row.last_year:>12,.0f}"
            f"{row.growth_percent:>7}%{row.calculated:>12,}{row.units:>10,}"
            + (f"  {row.change.reason}" if row.change else "")
        )


def print_year(year, forecasts):
    months = [date(year, number, 1) for number in range(1, 13)]
    print(f"Forecast for {year}")
    print(f"{'':<10}" + "".join(f"{month:%b}".rjust(8) for month in months) + "Total".rjust(9))
    totals = [0] * 12
    for sku, forecast in forecasts.items():
        units = [forecast[month].units for month in months]
        totals = [total + more for total, more in zip(totals, units)]
        print(f"{sku:<10}" + "".join(f"{n:>8,}" for n in units) + f"{sum(units):>9,}")
    print(f"{'Total':<10}" + "".join(f"{n:>8,}" for n in totals) + f"{sum(totals):>9,}")


def main():
    choice = sys.argv[1].upper() if len(sys.argv) > 1 else "2027"
    with Session(get_engine()) as session:
        try:
            forecasts = forecast_for_all(session)
        except ValueError as problem:
            raise SystemExit(str(problem))

    if choice in ("2027", "2028"):
        print_year(int(choice), forecasts)
    elif choice in forecasts:
        print_item(choice, forecasts[choice])
    else:
        raise SystemExit(f"{choice} is not an item. Use a SKU such as TB-24-WHT, or 2027 or 2028.")


if __name__ == "__main__":
    main()
