"""Changes one month of an item's forecast, always with a reason. Older changes are kept.

python change_forecast.py TB-24-WHT 2027-08 1200 "A store is adding White in August"

Add --practice to see what would happen without saving it.
"""

import argparse
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from db import get_engine
from forecast import forecast_for_all, share_before_end
from models import ForecastChange, Item
from on_hand import DEMO_DATE


def change_forecast(session, sku, month, new_units, reason, today=DEMO_DATE):
    """Adds a change. The old number is looked up here, so nobody can type it in wrong."""
    reason = reason.strip()
    if not reason:
        raise ValueError("Every change needs a reason.")
    if new_units < 0:
        raise ValueError("A forecast can't be below zero.")
    if month < today.replace(day=1):
        raise ValueError(f"{month:%B %Y} is already over, so its forecast can't be changed.")

    # The lock makes a second person wait, so their old number includes the first person's change
    item = session.scalar(select(Item).where(Item.sku == sku).with_for_update())
    if item is None:
        raise ValueError(f"There is no item with the SKU {sku}.")

    forecast = forecast_for_all(session, today)[sku]
    if month not in forecast:
        raise ValueError(f"The forecast only goes up to {max(forecast):%B %Y}.")
    if share_before_end(month, item.end_date) == 0:
        raise ValueError(f"{sku} ends on {item.end_date}, so it has no forecast in {month:%B %Y}.")
    old_units = forecast[month].units
    if new_units == old_units:
        raise ValueError(f"The forecast for {month:%B %Y} is already {old_units:,}.")

    change = ForecastChange(
        item=item, month=month, old_units=old_units, new_units=new_units, reason=reason, changed_on=today
    )
    session.add(change)
    session.flush()
    return change


def read_month(typed):
    return datetime.strptime(typed, "%Y-%m").date()


def read_command():
    parser = argparse.ArgumentParser(description="Changes one month of an item's forecast.")
    parser.add_argument("sku", type=str.upper)
    parser.add_argument("month", type=read_month, help="such as 2027-08")
    parser.add_argument("units", type=int, help="the new forecast")
    parser.add_argument("reason")
    parser.add_argument("--practice", action="store_true", help="show the result without saving it")
    return parser.parse_args()


def main():
    command = read_command()
    with Session(get_engine()) as session:
        try:
            change = change_forecast(session, command.sku, command.month, command.units, command.reason)
        except ValueError as problem:
            raise SystemExit(f"Not saved. {problem}")

        print(f"{command.sku} {change.month:%B %Y}: {change.old_units:,} before, {change.new_units:,} after")
        print(f"Reason: {change.reason}")
        if command.practice:
            session.rollback()
            print("Practice only. Nothing was saved.")
        else:
            session.commit()
            print("Saved.")


if __name__ == "__main__":
    main()
