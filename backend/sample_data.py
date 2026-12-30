"""The made-up suppliers and items."""

from datetime import date

from models import Item, Supplier

SIZES = [12, 16, 20, 24, 32, 40, 64]

# color, code in the SKU, plan, cushion weeks, sizes
COLORS = [
    ("Black", "BLK", "core", 4, SIZES),
    ("White", "WHT", "core", 3, SIZES),
    ("Navy", "NVY", "core", 3, SIZES),
    ("Stone", "STN", "core", 3, SIZES),
    ("Sage", "SGE", "running out", 0, SIZES),
    ("Coral", "COR", "seasonal", 0, [24]),
]

END_DATES = {
    "TB-24-NVY": date(2027, 11, 22),  # the new logo replaces it
    "TB-24-SGE": date(2027, 9, 6),  # target date for selling it all
}


def build_suppliers():
    return [
        Supplier(name="Supplier A", lead_time_weeks=13, minimum_units=3000),
        Supplier(name="Supplier B", lead_time_weeks=15, minimum_units=10000),
        Supplier(name="Supplier C", lead_time_weeks=8, minimum_units=1000),
    ]


def build_items(preferred, backup):
    items = []
    for color, code, plan, cushion_weeks, sizes in COLORS:
        for size in sizes:
            sku = f"TB-{size}-{code}"
            items.append(
                Item(
                    sku=sku,
                    style="Trail Bottle",
                    size_oz=size,
                    color=color,
                    plan=plan,
                    end_date=END_DATES.get(sku),
                    cushion_weeks=cushion_weeks,
                    preferred_supplier=preferred,
                    backup_supplier=backup,
                )
            )
    return items
