"""The only way the app changes stock: by adding a movement. Nothing here edits an old one."""

from sqlalchemy import insert, select

from below_zero import days_below_zero
from models import Item, PurchaseOrder, StockMovement
from on_hand import DEMO_DATE


class BelowZero(Exception):
    """The movement would take stock below zero, and nobody has confirmed it."""

    def __init__(self, sku, day, units):
        super().__init__(f"{sku} would be at {units:,} at the end of {day}.")
        self.sku = sku
        self.day = day
        self.units = units


def record_sale(session, sku, units_sold, day, reason, confirmed=False):
    if units_sold <= 0:
        raise ValueError("Units sold must be above zero. The app adds the minus sign.")
    return _add(session, sku, day, -units_sold, "sold", reason, confirmed)


def record_adjustment(session, sku, units, day, reason, confirmed=False):
    if units == 0:
        raise ValueError("An adjustment can't be zero.")
    return _add(session, sku, day, units, "adjusted", reason, confirmed)


def receive_order(session, po_number, day):
    """Adds a PO's units to stock and fills in its actual arrival date, both or neither."""
    # The lock makes a second person wait, so the same PO can't be received twice
    order = session.scalar(select(PurchaseOrder).where(PurchaseOrder.po_number == po_number).with_for_update())
    if order is None:
        raise ValueError(f"There is no PO with the number {po_number}.")
    if order.actual_arrival:
        raise ValueError(f"{po_number} already arrived on {order.actual_arrival}.")
    if day < order.ordered_on:
        raise ValueError(f"{po_number} was ordered on {order.ordered_on}, so it can't arrive before that.")
    _check_not_in_the_future(day)

    order.actual_arrival = day
    movement = StockMovement(
        item=order.item,
        moved_on=day,
        entered_on=DEMO_DATE,
        units=order.units,
        type="received",
        reason=f"{po_number} arrived",
        purchase_order=order,
    )
    session.add(movement)
    session.flush()
    return movement


def _add(session, sku, day, units, type_, reason, confirmed):
    reason = reason.strip()
    if not reason:
        raise ValueError("Every movement needs a reason.")
    _check_not_in_the_future(day)

    # The lock makes a second person wait, so two people can't both sell the last bottles
    item = session.scalar(select(Item).where(Item.sku == sku).with_for_update())
    if item is None:
        raise ValueError(f"There is no item with the SKU {sku}.")

    # The mark has to be on the row from the start, because a saved row can't be changed
    problem = _first_problem(session, item, day, units, type_, reason)
    if problem and not confirmed:
        raise BelowZero(sku, problem.moved_on, problem.on_hand)
    if problem:
        reason = f"{reason} (below zero, confirmed)"

    movement = StockMovement(
        item=item, moved_on=day, entered_on=DEMO_DATE, units=units, type=type_, reason=reason
    )
    session.add(movement)
    session.flush()
    return movement


def _first_problem(session, item, day, units, type_, reason):
    """Tries the movement, looks for the first day below zero, then undoes it."""
    if units > 0:
        return None  # stock coming in can't take it below zero
    trial = session.begin_nested()
    session.execute(
        insert(StockMovement).values(
            item_id=item.id, moved_on=day, entered_on=DEMO_DATE, units=units, type=type_, reason=reason
        )
    )
    # Stock going out can cause a problem on its own day or on any later day
    problems = days_below_zero(session, item.id, since=day)
    trial.rollback()
    return problems[0] if problems else None


def _check_not_in_the_future(day):
    if day > DEMO_DATE:
        raise ValueError(f"{day} is in the future. Today is {DEMO_DATE} in this demo.")
