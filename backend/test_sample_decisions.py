from decimal import Decimal

import pytest

from sample_data import build_items, build_suppliers
from sample_decisions import TODAY, build_decisions, build_quotes
from sample_movements import build_movements
from sample_orders import build_orders


@pytest.fixture(scope="module")
def sample():
    suppliers = build_suppliers()
    items = {item.sku: item for item in build_items(suppliers[0], suppliers[2])}
    orders = build_orders(items)
    quotes = build_quotes(items, {supplier.name: supplier for supplier in suppliers})
    return {
        "orders": orders,
        "movements": build_movements(items, orders),
        "quotes": quotes,
        "decisions": build_decisions(items, quotes),
    }


def test_one_quote_is_chosen_each_time(sample):
    chosen = [(q.supplier.name, q.units) for q in sample["quotes"] if q.chosen]
    assert chosen == [("Supplier A", 5200), ("Supplier A", 6000)]


def test_quotes_meet_the_supplier_minimum(sample):
    assert all(q.units >= q.supplier.minimum_units for q in sample["quotes"])


def test_the_backup_costs_20_percent_more(sample):
    prices = {q.supplier.name: q.unit_price for q in sample["quotes"] if q.quoted_on == TODAY and q.units == 6000}
    assert prices["Supplier C"] == prices["Supplier A"] * Decimal("1.20")


def test_the_july_pick_became_a_po(sample):
    pick = sample["quotes"][0]
    (order,) = [o for o in sample["orders"] if o.po_number == "PO-1040"]
    assert (order.item, order.supplier, order.units, order.unit_price) == (
        pick.item, pick.supplier, pick.units, pick.unit_price
    )


def test_saved_on_hand_matches_the_movements(sample):
    for decision in sample["decisions"]:
        on_hand = sum(
            m.units
            for m in sample["movements"]
            if m.item is decision.item and m.moved_on < decision.decided_on
        )
        assert decision.numbers["on_hand"] == on_hand


def test_todays_navy_quote_is_still_waiting_for_the_manager_and_finance(sample):
    answers = [d.made_by for d in sample["decisions"] if d.item.sku == "TB-24-NVY" and d.decided_on == TODAY and d.answer]
    assert answers == ["Inventory team"]
