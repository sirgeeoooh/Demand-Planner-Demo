"""Finds the days when an item's stock was below zero, which should never happen."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db import get_engine
from models import Item, StockMovement


def days_below_zero(session, item_id=None, since=None):
    """Gives (SKU, day, on hand) for each day with movements that ended below zero, oldest first."""
    # Step 1: add up each item's movements day by day
    each_day = (
        select(StockMovement.item_id, StockMovement.moved_on, func.sum(StockMovement.units).label("units"))
        .group_by(StockMovement.item_id, StockMovement.moved_on)
        .subquery()
    )
    # Step 2: keep a running total for each item, like the balance on a bank statement
    running = select(
        each_day.c.item_id,
        each_day.c.moved_on,
        func.sum(each_day.c.units)
        .over(partition_by=each_day.c.item_id, order_by=each_day.c.moved_on)
        .label("on_hand"),
    ).subquery()
    # Step 3: keep only the days below zero
    query = (
        select(Item.sku, running.c.moved_on, running.c.on_hand)
        .join(Item, Item.id == running.c.item_id)
        .where(running.c.on_hand < 0)
        .order_by(running.c.moved_on, Item.sku)
    )
    if item_id is not None:
        query = query.where(running.c.item_id == item_id)
    if since is not None:
        query = query.where(running.c.moved_on >= since)
    return session.execute(query).all()


def main():
    with Session(get_engine()) as session:
        problems = days_below_zero(session)
    if not problems:
        print("No item has ever been below zero.")
        return
    print("Something is wrong. These items were below zero at the end of these days:")
    for sku, day, units in problems:
        print(f"{sku:<10} {day} {units:>8,}")


if __name__ == "__main__":
    main()
