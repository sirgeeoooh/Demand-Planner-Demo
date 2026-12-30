from datetime import timedelta

from sample_data import build_items, build_suppliers
from sample_orders import build_orders


def all_orders():
    supplier_a, _, supplier_c = build_suppliers()
    items = build_items(supplier_a, supplier_c)
    return build_orders({item.sku: item for item in items})


def on_the_way():
    return [order for order in all_orders() if order.actual_arrival is None]


def test_22000_units_are_on_the_way_across_6_orders():
    assert len(on_the_way()) == 6
    assert sum(order.units for order in on_the_way()) == 22000


def test_only_the_stone_20_oz_order_is_running_late():
    late = [o.item.sku for o in on_the_way() if o.current_arrival > o.original_arrival]
    assert late == ["TB-20-STN"]


def test_original_arrival_is_the_order_date_plus_the_lead_time():
    for order in all_orders():
        lead_time = timedelta(weeks=order.supplier.lead_time_weeks)
        assert order.original_arrival == order.ordered_on + lead_time
