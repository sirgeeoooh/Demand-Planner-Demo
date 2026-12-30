"""The made-up stock movements: what was sold, received and adjusted in 2026."""

from calendar import monthrange
from datetime import date, timedelta

from models import StockMovement

FIRST_DAY = date(2026, 1, 1)
LAST_DAY = date(2027, 1, 3)  # the day before the demo's fixed date

# SKU: (sales in a normal week, on hand on January 4, 2027)
ITEMS = {
    "TB-12-BLK": (130, 3050),
    "TB-16-BLK": (175, 4300),
    "TB-20-BLK": (240, 5850),
    "TB-24-BLK": (440, 0),
    "TB-32-BLK": (265, 3150),
    "TB-40-BLK": (240, 5700),
    "TB-64-BLK": (110, 2850),
    "TB-12-WHT": (65, 1600),
    "TB-16-WHT": (90, 1100),
    "TB-20-WHT": (120, 2850),
    "TB-24-WHT": (220, 1600),
    "TB-32-WHT": (130, 3250),
    "TB-40-WHT": (120, 2650),
    "TB-64-WHT": (55, 1550),
    "TB-12-NVY": (65, 1600),
    "TB-16-NVY": (90, 2450),
    "TB-20-NVY": (120, 2850),
    "TB-24-NVY": (220, 4000),
    "TB-32-NVY": (130, 3250),
    "TB-40-NVY": (120, 1400),
    "TB-64-NVY": (55, 1600),
    "TB-12-STN": (50, 1250),
    "TB-16-STN": (65, 1800),
    "TB-20-STN": (330, 2200),
    "TB-24-STN": (165, 3600),
    "TB-32-STN": (100, 2350),
    "TB-40-STN": (90, 2400),
    "TB-64-STN": (40, 1150),
    "TB-12-SGE": (30, 1800),
    "TB-16-SGE": (40, 1500),
    "TB-20-SGE": (45, 2300),
    "TB-24-SGE": (100, 12000),
    "TB-32-SGE": (50, 1900),
    "TB-40-SGE": (40, 1600),
    "TB-64-SGE": (20, 900),
    "TB-24-COR": (100, 3000),
}

# How busy each month is, compared with a normal week (rule 2 in the plan)
SEASON = {1: 0.7, 2: 0.7, 3: 0.9, 4: 1.0, 5: 1.1, 6: 1.3, 7: 1.3, 8: 1.1, 9: 0.8, 10: 0.8, 11: 1.1, 12: 1.2}

# How busy each weekday is, Monday to Sunday. They average 1.
WEEKDAY = [0.8, 0.9, 0.9, 1.0, 1.2, 1.2, 1.0]

# Core colors grow 10% a year, so 2026 sold less than the normal week above
GROWTH = {"core": 1.10, "running out": 1.00, "seasonal": 1.00}

# Black 24 oz sold nothing from this day on, because there was none left
SOLD_OUT_FROM = {"TB-24-BLK": date(2026, 12, 21)}

# SKU, date, units, reason
ADJUSTMENTS = [
    ("TB-20-STN", date(2026, 9, 14), -12, "Damaged in the warehouse"),
    ("TB-24-WHT", date(2026, 12, 30), -19, "Count was lower than expected"),
]


# Fixes to history are new rows, never edits to old ones (rule 8 in the plan)
# SKU, date it happened, date it was entered, units, type, reason
CORRECTIONS = [
    ("TB-24-WHT", date(2026, 7, 31), date(2026, 8, 3), -1, "sold", "Sale recorded late"),
    ("TB-24-WHT", date(2026, 7, 31), date(2026, 8, 3), 1, "adjusted", "Count found one more"),
]


def month_sales(sku, plan, year, month):
    """Units one item sells in a whole month."""
    normal_week, _ = ITEMS[sku]
    if year == 2026:
        normal_week = normal_week / GROWTH[plan]
    weeks = monthrange(year, month)[1] / 7
    return round(normal_week * SEASON[month] * weeks)


def daily_sales(sku, plan):
    """Spreads each month's sales over its days. Gives a list of (day, units)."""
    sales = []
    for year, month in [(2026, m) for m in range(1, 13)] + [(2027, 1)]:
        total = month_sales(sku, plan, year, month)
        days = [date(year, month, d) for d in range(1, monthrange(year, month)[1] + 1)]
        all_weights = sum(WEEKDAY[day.weekday()] for day in days)

        # Round the running total, not each day, so the days add up to the month exactly
        weight_so_far = 0
        sold_so_far = 0
        for day in days:
            weight_so_far += WEEKDAY[day.weekday()]
            target = round(total * weight_so_far / all_weights)
            sales.append((day, target - sold_so_far))
            sold_so_far = target

    stop = SOLD_OUT_FROM.get(sku, LAST_DAY + timedelta(days=1))
    return [(day, units) for day, units in sales if units and day <= LAST_DAY and day < stop]


def build_corrections(items_by_sku):
    return [
        StockMovement(
            item=items_by_sku[sku], moved_on=day, entered_on=entered, units=units, type=type_, reason=reason
        )
        for sku, day, entered, units, type_, reason in CORRECTIONS
    ]


def build_movements(items_by_sku, orders):
    movements = []
    for sku, (_, on_hand_now) in ITEMS.items():
        item = items_by_sku[sku]
        changes = [
            StockMovement(
                item=item, moved_on=day, entered_on=day, units=-units, type="sold", reason="Daily sales"
            )
            for day, units in daily_sales(sku, item.plan)
        ]
        changes += [
            StockMovement(
                item=item,
                moved_on=order.actual_arrival,
                entered_on=order.actual_arrival,
                units=order.units,
                type="received",
                reason=f"{order.po_number} arrived",
                purchase_order=order,
            )
            for order in orders
            if order.item is item and order.actual_arrival
        ]
        changes += [
            StockMovement(
                item=item, moved_on=day, entered_on=day, units=units, type="adjusted", reason=reason
            )
            for adjusted_sku, day, units, reason in ADJUSTMENTS
            if adjusted_sku == sku
        ]

        # Work backwards: the opening count is whatever makes today's on hand come out right
        opening = on_hand_now - sum(change.units for change in changes)
        movements.append(
            StockMovement(
                item=item,
                moved_on=FIRST_DAY,
                entered_on=FIRST_DAY,
                units=opening,
                type="adjusted",
                reason="Opening count",
            )
        )
        movements += changes
    return movements + build_corrections(items_by_sku)
