from sample_data import build_items, build_suppliers


def items_by_sku():
    supplier_a, _, supplier_c = build_suppliers()
    return {item.sku: item for item in build_items(supplier_a, supplier_c)}


def test_there_are_36_different_skus():
    assert len(items_by_sku()) == 36


def test_seasonal_items_have_one_color_and_one_size():
    seasonal = [i.sku for i in items_by_sku().values() if i.plan == "seasonal"]
    assert seasonal == ["TB-24-COR"]


def test_cushion_weeks_follow_rule_3():
    for item in items_by_sku().values():
        if item.plan != "core":
            assert item.cushion_weeks == 0
        elif item.color == "Black":
            assert item.cushion_weeks == 4
        else:
            assert item.cushion_weeks == 3


def test_preferred_takes_13_weeks_and_backup_takes_8():
    for item in items_by_sku().values():
        assert item.preferred_supplier.lead_time_weeks == 13
        assert item.backup_supplier.lead_time_weeks == 8
