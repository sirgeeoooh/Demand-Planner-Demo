"""Works out on hand by adding up stock movements. Nothing here is ever saved."""

import sys
from datetime import date

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from db import get_engine
from models import Item, StockMovement

DEMO_DATE = date(2027, 1, 4)  # the demo's fixed "today"


def on_hand_for_all(session, as_of=DEMO_DATE):
    """Gives {SKU: units} for every item, counting movements through the end of that day."""
    query = (
        select(Item.sku, func.coalesce(func.sum(StockMovement.units), 0))
        # An outer join keeps items that have no movements yet, so they show as 0
        .outerjoin(
            StockMovement,
            and_(StockMovement.item_id == Item.id, StockMovement.moved_on <= as_of),
        )
        .group_by(Item.id)
        .order_by(Item.id)
    )
    return {sku: units for sku, units in session.execute(query)}


def on_hand(session, sku, as_of=DEMO_DATE):
    """Gives on hand for one item."""
    item_id = session.scalar(select(Item.id).where(Item.sku == sku))
    if item_id is None:
        raise ValueError(f"There is no item with the SKU {sku}.")
    return session.scalar(
        select(func.coalesce(func.sum(StockMovement.units), 0)).where(
            StockMovement.item_id == item_id, StockMovement.moved_on <= as_of
        )
    )


def main():
    try:
        as_of = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else DEMO_DATE
    except ValueError:
        raise SystemExit("Write the date as year-month-day, such as 2026-12-31.")

    with Session(get_engine()) as session:
        stock = on_hand_for_all(session, as_of)

    print(f"On hand at the end of {as_of}")
    for sku, units in stock.items():
        print(f"{sku:<10} {units:>8,}")
    print(f"{'Total':<10} {sum(stock.values()):>8,}")


if __name__ == "__main__":
    main()
