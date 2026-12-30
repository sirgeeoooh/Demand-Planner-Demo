"""The made-up quotes, notes and approvals."""

from datetime import date
from decimal import Decimal

from models import Decision, Quote

JULY = date(2026, 7, 6)
TODAY = date(2027, 1, 4)

# SKU, supplier, units, $/pc, date, chosen
QUOTES = [
    ("TB-24-NVY", "Supplier A", 5200, "5.20", JULY, True),
    ("TB-24-NVY", "Supplier A", 10400, "4.60", JULY, False),
    ("TB-24-NVY", "Supplier B", 10400, "4.55", JULY, False),
    ("TB-24-NVY", "Supplier A", 6000, "5.40", TODAY, True),
    ("TB-24-NVY", "Supplier A", 12000, "4.80", TODAY, False),
    ("TB-24-NVY", "Supplier A", 18000, "4.40", TODAY, False),
    ("TB-24-NVY", "Supplier B", 12000, "4.65", TODAY, False),
    ("TB-24-NVY", "Supplier C", 6000, "6.48", TODAY, False),  # the backup: 20% more than A
]

NAVY_IN_JULY = {"on_hand": 4204}
NAVY_TODAY = {"on_hand": 4000, "runs_out": "2027-05-28", "suggested_order": 6000}

# SKU, date of the chosen quote it is about (if any), type, who, answer, note, date, that day's numbers
DECISIONS = [
    ("TB-24-NVY", JULY, "team agreement", "Inventory team", "agreed", None, JULY, NAVY_IN_JULY),
    ("TB-24-NVY", JULY, "team agreement", "Manager", "agreed", None, JULY, NAVY_IN_JULY),
    ("TB-24-NVY", JULY, "finance answer", "Finance", "approved", None, JULY, NAVY_IN_JULY),
    (
        "TB-24-WHT", None, "note", "Planner", None,
        "Asked the supplier to move the 3,000 up from Mar 29 to Mar 15. Waiting on a reply.",
        date(2026, 12, 28),
        {"on_hand": 1817, "runs_out": "2027-03-14", "gap_weeks": 2},
    ),
    (
        "TB-24-SGE", None, "note", "Planner", None,
        "Bundle sage with a straw lid now to protect the price. Check again in May, "
        "and discount sage only if we are still behind.",
        TODAY,
        {"on_hand": 12000, "forecast_a_week": 101, "needed_a_week": 343},
    ),
    (
        "TB-24-NVY", TODAY, "note", "Planner", None,
        "The new logo launches Nov 22. 6,000 units covers us until then with about 50 left over. "
        "The bigger orders cost less per piece, but we would be left with at least 6,000 bottles in the old logo.",
        TODAY,
        NAVY_TODAY,
    ),
    (
        "TB-24-NVY", TODAY, "team agreement", "Inventory team", "agreed",
        "4,000 on hand matches our last count.",
        TODAY,
        NAVY_TODAY,
    ),
    # No row for the manager yet, which means we are still waiting for that answer
]


def build_quotes(items_by_sku, suppliers_by_name):
    return [
        Quote(
            item=items_by_sku[sku],
            supplier=suppliers_by_name[supplier],
            units=units,
            unit_price=Decimal(price),
            quoted_on=day,
            chosen=chosen,
        )
        for sku, supplier, units, price, day, chosen in QUOTES
    ]


def build_decisions(items_by_sku, quotes):
    chosen = {(quote.item.sku, quote.quoted_on): quote for quote in quotes if quote.chosen}
    return [
        Decision(
            item=items_by_sku[sku],
            quote=chosen[(sku, quote_day)] if quote_day else None,
            type=type_,
            made_by=made_by,
            answer=answer,
            note=note,
            decided_on=day,
            numbers=numbers,
        )
        for sku, quote_day, type_, made_by, answer, note, day, numbers in DECISIONS
    ]
