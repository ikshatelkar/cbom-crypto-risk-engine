PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4}


def test_priority_order_mapping_prefers_lower_band_number():
    bands = ["P4", "P3", "P1", "P2"]
    highest = min(bands, key=lambda b: PRIORITY_ORDER.get(b, PRIORITY_ORDER["P4"]))
    assert highest == "P1"


def test_priority_order_default_unknown_band_as_lowest_priority():
    bands = ["P4", "PX"]
    highest = min(bands, key=lambda b: PRIORITY_ORDER.get(b, PRIORITY_ORDER["P4"]))
    assert highest == "P4"
