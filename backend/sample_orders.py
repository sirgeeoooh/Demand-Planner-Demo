"""The made-up purchase orders."""

from datetime import date
from decimal import Decimal

from models import PurchaseOrder

# PO number, SKU, units, $/pc, ordered, original arrival, current arrival, actual arrival
ORDERS = [
    # Already arrived
    ("PO-1008", "TB-24-BLK", 14000, "5.20", date(2025, 12, 8), date(2026, 3, 9), date(2026, 3, 9), date(2026, 3, 9)),
    ("PO-1009", "TB-32-BLK", 12000, "6.00", date(2025, 12, 15), date(2026, 3, 16), date(2026, 3, 16), date(2026, 3, 16)),
    ("PO-1010", "TB-64-BLK", 3000, "8.40", date(2025, 12, 15), date(2026, 3, 16), date(2026, 3, 16), date(2026, 3, 16)),
    ("PO-1011", "TB-16-BLK", 5000, "4.50", date(2025, 12, 22), date(2026, 3, 23), date(2026, 3, 23), date(2026, 3, 23)),
    ("PO-1012", "TB-24-WHT", 9000, "5.20", date(2025, 12, 22), date(2026, 3, 23), date(2026, 3, 23), date(2026, 3, 23)),
    ("PO-1013", "TB-40-BLK", 7000, "6.70", date(2025, 12, 22), date(2026, 3, 23), date(2026, 3, 23), date(2026, 3, 23)),
    ("PO-1014", "TB-16-WHT", 4000, "4.50", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1015", "TB-20-BLK", 7000, "4.85", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1016", "TB-20-STN", 13000, "4.85", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1017", "TB-24-NVY", 6000, "5.20", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1018", "TB-24-STN", 4500, "5.20", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1019", "TB-32-NVY", 4000, "6.00", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1020", "TB-32-WHT", 4000, "6.00", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1021", "TB-40-WHT", 3000, "6.70", date(2025, 12, 29), date(2026, 3, 30), date(2026, 3, 30), date(2026, 3, 30)),
    ("PO-1022", "TB-12-BLK", 7000, "4.20", date(2026, 1, 5), date(2026, 4, 6), date(2026, 4, 13), date(2026, 4, 13)),  # came a week late
    ("PO-1023", "TB-32-STN", 5500, "6.00", date(2026, 1, 5), date(2026, 4, 6), date(2026, 4, 6), date(2026, 4, 6)),
    ("PO-1024", "TB-20-NVY", 3000, "4.85", date(2026, 1, 12), date(2026, 4, 13), date(2026, 4, 13), date(2026, 4, 13)),
    ("PO-1025", "TB-20-WHT", 3000, "4.85", date(2026, 1, 12), date(2026, 4, 13), date(2026, 4, 13), date(2026, 4, 13)),
    ("PO-1026", "TB-40-NVY", 5000, "6.70", date(2026, 1, 19), date(2026, 4, 20), date(2026, 4, 20), date(2026, 4, 20)),
    ("PO-1027", "TB-12-NVY", 3500, "4.20", date(2026, 1, 26), date(2026, 4, 27), date(2026, 4, 27), date(2026, 4, 27)),
    ("PO-1028", "TB-12-WHT", 3500, "4.20", date(2026, 1, 26), date(2026, 4, 27), date(2026, 4, 27), date(2026, 4, 27)),
    ("PO-1029", "TB-40-STN", 5000, "6.70", date(2026, 1, 26), date(2026, 4, 27), date(2026, 4, 27), date(2026, 4, 27)),
    ("PO-1030", "TB-16-NVY", 5000, "4.50", date(2026, 2, 2), date(2026, 5, 4), date(2026, 5, 4), date(2026, 5, 4)),
    ("PO-1031", "TB-16-STN", 3500, "4.50", date(2026, 2, 16), date(2026, 5, 18), date(2026, 5, 18), date(2026, 5, 18)),
    ("PO-1032", "TB-64-WHT", 3000, "8.40", date(2026, 2, 16), date(2026, 5, 18), date(2026, 5, 18), date(2026, 5, 18)),
    ("PO-1033", "TB-64-NVY", 3000, "8.40", date(2026, 2, 23), date(2026, 5, 25), date(2026, 5, 25), date(2026, 5, 25)),
    ("PO-1034", "TB-24-COR", 5000, "5.20", date(2026, 4, 6), date(2026, 7, 6), date(2026, 7, 6), date(2026, 7, 6)),
    ("PO-1035", "TB-40-WHT", 3500, "6.70", date(2026, 6, 22), date(2026, 9, 21), date(2026, 9, 21), date(2026, 9, 21)),
    ("PO-1036", "TB-64-BLK", 3500, "8.40", date(2026, 6, 22), date(2026, 9, 21), date(2026, 9, 21), date(2026, 9, 21)),
    ("PO-1037", "TB-20-NVY", 3500, "4.85", date(2026, 7, 6), date(2026, 10, 5), date(2026, 10, 5), date(2026, 10, 5)),
    ("PO-1038", "TB-20-WHT", 3500, "4.85", date(2026, 7, 6), date(2026, 10, 5), date(2026, 10, 5), date(2026, 10, 5)),
    ("PO-1039", "TB-24-STN", 4500, "5.20", date(2026, 7, 6), date(2026, 10, 5), date(2026, 10, 5), date(2026, 10, 5)),
    ("PO-1040", "TB-24-NVY", 5200, "5.20", date(2026, 7, 6), date(2026, 10, 5), date(2026, 10, 5), date(2026, 10, 5)),
    ("PO-1041", "TB-16-BLK", 5000, "4.50", date(2026, 7, 13), date(2026, 10, 12), date(2026, 10, 12), date(2026, 10, 12)),
    ("PO-1042", "TB-40-BLK", 6500, "6.70", date(2026, 7, 20), date(2026, 10, 19), date(2026, 10, 19), date(2026, 10, 19)),
    ("PO-1043", "TB-20-BLK", 6500, "4.85", date(2026, 7, 27), date(2026, 10, 26), date(2026, 11, 2), date(2026, 11, 2)),  # came a week late
    ("PO-1044", "TB-32-NVY", 3500, "6.00", date(2026, 8, 10), date(2026, 11, 9), date(2026, 11, 9), date(2026, 11, 9)),
    ("PO-1045", "TB-32-WHT", 3500, "6.00", date(2026, 8, 10), date(2026, 11, 9), date(2026, 11, 9), date(2026, 11, 9)),
    # Still on the way
    ("PO-1051", "TB-24-BLK", 5000, "5.30", date(2026, 10, 26), date(2027, 1, 25), date(2027, 1, 25), None),
    ("PO-1052", "TB-20-STN", 5000, "4.90", date(2026, 11, 9), date(2027, 2, 8), date(2027, 3, 1), None),  # running late
    ("PO-1053", "TB-32-BLK", 3000, "6.10", date(2026, 11, 16), date(2027, 2, 15), date(2027, 2, 15), None),
    ("PO-1054", "TB-16-WHT", 3000, "4.60", date(2026, 12, 7), date(2027, 3, 8), date(2027, 3, 8), None),
    ("PO-1055", "TB-40-NVY", 3000, "6.80", date(2026, 12, 21), date(2027, 3, 22), date(2027, 3, 22), None),
    ("PO-1056", "TB-24-WHT", 3000, "5.60", date(2026, 12, 28), date(2027, 3, 29), date(2027, 3, 29), None),
]


def build_orders(items_by_sku):
    """Each order goes to the item's preferred supplier."""
    orders = []
    for number, sku, units, price, ordered, original, current, actual in ORDERS:
        item = items_by_sku[sku]
        orders.append(
            PurchaseOrder(
                po_number=number,
                item=item,
                supplier=item.preferred_supplier,
                units=units,
                unit_price=Decimal(price),
                ordered_on=ordered,
                original_arrival=original,
                current_arrival=current,
                actual_arrival=actual,
            )
        )
    return orders
