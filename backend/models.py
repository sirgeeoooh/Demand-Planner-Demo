"""The tables. Each class is one table, and each line in it is one column."""

from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        CheckConstraint("lead_time_weeks > 0", name="lead_time_above_zero"),
        CheckConstraint("minimum_units > 0", name="minimum_above_zero"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    lead_time_weeks: Mapped[int]
    minimum_units: Mapped[int]  # the smallest order they accept


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        UniqueConstraint("style", "size_oz", "color", name="one_sku_per_style_size_color"),
        CheckConstraint("size_oz > 0", name="size_above_zero"),
        CheckConstraint("plan IN ('core', 'seasonal', 'running out')", name="known_plan"),
        CheckConstraint("cushion_weeks >= 0", name="cushion_not_negative"),
        CheckConstraint("preferred_supplier_id <> backup_supplier_id", name="two_different_suppliers"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(unique=True)
    style: Mapped[str]
    size_oz: Mapped[int]
    color: Mapped[str]
    plan: Mapped[str]
    end_date: Mapped[date | None]  # empty when the item has no end date
    cushion_weeks: Mapped[int]
    preferred_supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    backup_supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))

    # Shortcuts for Python, not columns: item.preferred_supplier.name
    preferred_supplier: Mapped[Supplier] = relationship(foreign_keys=[preferred_supplier_id])
    backup_supplier: Mapped[Supplier] = relationship(foreign_keys=[backup_supplier_id])


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        CheckConstraint("units > 0", name="po_units_above_zero"),
        CheckConstraint("unit_price > 0", name="po_price_above_zero"),
        CheckConstraint("original_arrival >= ordered_on", name="po_original_after_order"),
        CheckConstraint("current_arrival >= ordered_on", name="po_current_after_order"),
        CheckConstraint("actual_arrival >= ordered_on", name="po_actual_after_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    po_number: Mapped[str] = mapped_column(unique=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    units: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # exact dollars and cents
    ordered_on: Mapped[date]
    original_arrival: Mapped[date]  # the first promise, never changed
    current_arrival: Mapped[date]  # the latest promise
    actual_arrival: Mapped[date | None]  # empty until the order arrives

    item: Mapped[Item] = relationship()
    supplier: Mapped[Supplier] = relationship()


class StockMovement(Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint(
            "(type = 'received' AND units > 0)"
            " OR (type = 'sold' AND units < 0)"
            " OR (type = 'adjusted' AND units <> 0)",
            name="movement_type_matches_units",
        ),
        CheckConstraint("reason <> ''", name="movement_has_a_reason"),
        CheckConstraint(
            "(type = 'received') = (purchase_order_id IS NOT NULL)",
            name="only_received_stock_has_a_po",
        ),
        CheckConstraint("entered_on >= moved_on", name="entered_on_or_after_it_happened"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), index=True)
    moved_on: Mapped[date]  # the day it happened, which on hand uses
    entered_on: Mapped[date]  # the day someone typed it in
    units: Mapped[int]  # plus when stock comes in, minus when it goes out
    type: Mapped[str]
    reason: Mapped[str]
    purchase_order_id: Mapped[int | None] = mapped_column(ForeignKey("purchase_orders.id"))

    item: Mapped[Item] = relationship()
    purchase_order: Mapped[PurchaseOrder | None] = relationship()


class SavedForecast(Base):
    __tablename__ = "saved_forecasts"
    __table_args__ = (
        UniqueConstraint("item_id", "month", name="one_saved_forecast_per_item_and_month"),
        CheckConstraint("EXTRACT(DAY FROM month) = 1", name="saved_month_is_a_first_day"),
        CheckConstraint("units >= 0", name="saved_units_not_negative"),
        CheckConstraint("saved_on = month - 91", name="saved_13_weeks_before"),  # 13 weeks is 91 days
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    month: Mapped[date]  # the first day of the month, so July 2027 is 2027-07-01
    units: Mapped[int]
    saved_on: Mapped[date]

    item: Mapped[Item] = relationship()


class ForecastChange(Base):
    __tablename__ = "forecast_changes"
    __table_args__ = (
        CheckConstraint("EXTRACT(DAY FROM month) = 1", name="changed_month_is_a_first_day"),
        CheckConstraint("old_units >= 0 AND new_units >= 0", name="changed_units_not_negative"),
        CheckConstraint("old_units <> new_units", name="change_is_a_real_change"),
        CheckConstraint("reason <> ''", name="change_has_a_reason"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    month: Mapped[date]
    old_units: Mapped[int]
    new_units: Mapped[int]
    reason: Mapped[str]
    changed_on: Mapped[date]

    item: Mapped[Item] = relationship()


class Quote(Base):
    __tablename__ = "quotes"
    __table_args__ = (
        CheckConstraint("units > 0", name="quote_units_above_zero"),
        CheckConstraint("unit_price > 0", name="quote_price_above_zero"),
        # Quotes for the same item on the same day compete, so only one can be chosen
        Index(
            "one_chosen_quote_per_item_and_day",
            "item_id",
            "quoted_on",
            unique=True,
            postgresql_where=text("chosen"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    units: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    quoted_on: Mapped[date]
    chosen: Mapped[bool]  # the planner's pick, which finance may not have approved yet

    item: Mapped[Item] = relationship()
    supplier: Mapped[Supplier] = relationship()


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (
        CheckConstraint(
            "(type = 'note' AND answer IS NULL AND note IS NOT NULL AND note <> '')"
            " OR (type = 'team agreement' AND answer IS NOT NULL"
            " AND answer IN ('agreed', 'disagreed') AND quote_id IS NOT NULL)"
            " OR (type = 'finance answer' AND answer IS NOT NULL"
            " AND answer IN ('approved', 'rejected') AND quote_id IS NOT NULL)",
            name="decision_type_matches_answer",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    quote_id: Mapped[int | None] = mapped_column(ForeignKey("quotes.id"))
    type: Mapped[str]
    made_by: Mapped[str]
    answer: Mapped[str | None]  # empty for a note
    note: Mapped[str | None]
    decided_on: Mapped[date]
    numbers: Mapped[dict] = mapped_column(JSONB)  # what the numbers were that day, kept as a snapshot

    item: Mapped[Item] = relationship()
    quote: Mapped[Quote | None] = relationship()
