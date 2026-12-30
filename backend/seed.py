"""Creates the tables and adds the sample rows. Safe to run more than once."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db import get_engine
from history import add_entered_on, lock_history
from models import (
    Base,
    Decision,
    ForecastChange,
    Item,
    PurchaseOrder,
    Quote,
    SavedForecast,
    StockMovement,
    Supplier,
)
from sample_data import build_items, build_suppliers
from sample_decisions import build_decisions, build_quotes
from sample_forecasts import build_forecast_changes, build_saved_forecasts
from sample_movements import build_corrections, build_movements
from sample_orders import build_orders


def count(session, table):
    return session.scalar(select(func.count()).select_from(table))


def add_suppliers_and_items(session):
    if count(session, Supplier):
        print("Suppliers and items are already there. Nothing changed.")
        return
    supplier_a, supplier_b, supplier_c = build_suppliers()
    items = build_items(preferred=supplier_a, backup=supplier_c)
    session.add_all([supplier_a, supplier_b, supplier_c, *items])
    session.flush()  # sends the rows to the database, but doesn't save them for good yet
    print(f"Added {count(session, Supplier)} suppliers and {count(session, Item)} items.")


def add_orders(session):
    """Adds only the POs whose number isn't in the database yet."""
    items_by_sku = {item.sku: item for item in session.scalars(select(Item))}
    existing = set(session.scalars(select(PurchaseOrder.po_number)))
    new = [order for order in build_orders(items_by_sku) if order.po_number not in existing]
    session.add_all(new)
    session.flush()
    print(f"Added {len(new)} POs. There are now {count(session, PurchaseOrder)}.")


def add_movements(session):
    items_by_sku = {item.sku: item for item in session.scalars(select(Item))}
    if not count(session, StockMovement):
        orders = session.scalars(select(PurchaseOrder)).all()
        session.add_all(build_movements(items_by_sku, orders))
        session.flush()
        print(f"Added {count(session, StockMovement):,} stock movements.")
        return

    # The history is there, so add only the corrections that are missing
    existing = set(session.execute(select(StockMovement.item_id, StockMovement.reason)))
    new = [m for m in build_corrections(items_by_sku) if (m.item.id, m.reason) not in existing]
    session.add_all(new)
    print(f"Stock movements are already there. Added {len(new)} corrections.")


def add_forecasts(session):
    if count(session, SavedForecast):
        print("Forecasts are already there. Nothing changed.")
        return
    items_by_sku = {item.sku: item for item in session.scalars(select(Item))}
    session.add_all(build_saved_forecasts(items_by_sku))
    session.add_all(build_forecast_changes(items_by_sku))
    session.flush()
    print(
        f"Added {count(session, SavedForecast)} saved forecasts"
        f" and {count(session, ForecastChange)} forecast change."
    )


def add_quotes_and_decisions(session):
    if count(session, Quote):
        print("Quotes and decisions are already there. Nothing changed.")
        return
    items_by_sku = {item.sku: item for item in session.scalars(select(Item))}
    suppliers_by_name = {supplier.name: supplier for supplier in session.scalars(select(Supplier))}
    quotes = build_quotes(items_by_sku, suppliers_by_name)
    session.add_all(quotes)
    session.add_all(build_decisions(items_by_sku, quotes))
    session.flush()
    print(f"Added {count(session, Quote)} quotes and {count(session, Decision)} decisions.")


def main():
    engine = get_engine()
    Base.metadata.create_all(engine)  # skips tables that already exist

    with Session(engine) as session:
        if add_entered_on(session.connection()):
            print("Added the entered_on date to the stock movements.")
        add_suppliers_and_items(session)
        add_orders(session)
        add_movements(session)
        add_forecasts(session)
        add_quotes_and_decisions(session)
        lock_history(session.connection())
        print("The stock history and the forecast changes are locked.")
        session.commit()  # saves everything at once, or nothing if there is an error


if __name__ == "__main__":
    main()
