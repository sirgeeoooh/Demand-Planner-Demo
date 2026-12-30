"""Adds up what each item sold in each month, leaving out the weeks it was sold out."""

from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import case, func, select

from models import Item, StockMovement
from on_hand import DEMO_DATE

ONE_DAY = timedelta(days=1)


def month_length(month):
    return monthrange(month.year, month.month)[1]


@dataclass
class MonthSales:
    month: date  # the first day of the month
    sold: int = 0  # everything that sold
    counted_sold: int = 0  # what sold outside the sold-out weeks
    counted_days: int = 0  # days outside the sold-out weeks

    @property
    def full_month(self):
        """What a whole month would have sold at the pace of the days that count."""
        if not self.counted_days:
            raise ValueError(f"Sold out for all of {self.month:%B %Y}, so there is no pace to go by.")
        return self.counted_sold * month_length(self.month) / self.counted_days


def sold_out_weeks(days):
    """Finds the Monday of every week with a day that had nothing to sell.

    days is a list of (day, units sold, on hand at the end of the day).
    """
    return {
        day - timedelta(days=day.weekday())
        for day, sold, on_hand in days
        if on_hand <= 0 and sold == 0
    }


def every_day(changes, today):
    """Turns one item's changes into a row for every day from its first movement to yesterday."""
    days = []
    on_hand = 0
    day = min(changes)
    while day < today:
        change, sold = changes.get(day, (0, 0))
        on_hand += change
        days.append((day, sold, on_hand))
        day += ONE_DAY
    return days


def sales_by_month(session, today=DEMO_DATE):
    """Gives {SKU: {month: MonthSales}} for every item that has movements before today."""
    sold = case((StockMovement.type == "sold", -StockMovement.units), else_=0)
    query = (
        select(Item.sku, StockMovement.moved_on, func.sum(StockMovement.units), func.sum(sold))
        .join(StockMovement, StockMovement.item_id == Item.id)
        .where(StockMovement.moved_on < today)
        .group_by(Item.id, StockMovement.moved_on)
        .order_by(Item.id)
    )
    changes_by_sku = defaultdict(dict)
    for sku, day, change, units_sold in session.execute(query):
        changes_by_sku[sku][day] = (change, units_sold)

    history = {}
    for sku, changes in changes_by_sku.items():
        days = every_day(changes, today)
        skipped = sold_out_weeks(days)
        months = {}
        for day, units_sold, _ in days:
            first = day.replace(day=1)
            month = months.setdefault(first, MonthSales(first))
            month.sold += units_sold
            if day - timedelta(days=day.weekday()) not in skipped:
                month.counted_sold += units_sold
                month.counted_days += 1
        history[sku] = months
    return history
