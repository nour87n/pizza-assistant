"""Pure unit tests for the deterministic core (no LLM, no network).

Run from the project root:
    python tests/test_order.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pydantic import ValidationError  # noqa: E402

from assistant import Assistant  # noqa: E402
from order import (  # noqa: E402
    Line,
    Order,
    Ticket,
    apply,
    delivery_fee,
    missing,
    subtotal,
    ticket,
    total,
    unit,
)


def line(item, size="L", qty=1, options=None):
    return Line(item=item, size=size, qty=qty, options=options or [])


def full_order():
    return Order(
        restaurant="Pizza Aures",
        lines=[line("Reine", "L", 1)],
        zone="Batna centre",
        address="12 rue Didouche",
        phone="0550112233",
    )


# ---------------------------------------------------------------- prices

def test_unit_and_total():
    o = full_order()
    assert unit(o, o.lines[0]) == 1300
    assert subtotal(o) == 1300
    assert delivery_fee(o) == 0          # Batna centre is free
    assert total(o) == 1300


def test_free_delivery_threshold():
    o = full_order()
    o.lines[0].qty = 2                   # 2600 DA >= free_over 2500
    o.zone = "Tazoult"                   # normally 300 DA
    assert subtotal(o) == 2600
    assert delivery_fee(o) == 0
    assert total(o) == 2600


def test_paid_delivery_below_threshold():
    o = Order(
        restaurant="Pizza Aures",
        lines=[line("Margherita", "S", 1)],
        zone="Bouakal",
        address="x",
        phone="0550112233",
    )
    assert subtotal(o) == 600
    assert delivery_fee(o) == 150
    assert total(o) == 750


# ---------------------------------------------------------------- validation

def test_unknown_item_is_refused():
    o = Order()
    notes = apply(o, {
        "restaurant": "Pizza Aures",
        "ops": [{"op": "add", "item": "Sushi", "qty": 1}],
        "customer": {},
    })
    assert o.lines == []
    assert ("not_on_menu", ("Sushi", "Pizza Aures")) in notes


def test_unknown_operation_is_reported():
    o = Order(restaurant="Pizza Aures")
    notes = apply(o, {
        "restaurant": "Pizza Aures",
        "ops": [{"op": "explode", "item": "Reine"}],
        "customer": {},
    })
    assert ("bad_op", "explode") in notes
    assert o.lines == []


def test_quantity_bounds_are_enforced():
    o = Order(restaurant="Pizza Aures")
    notes = apply(o, {
        "restaurant": "Pizza Aures",
        "ops": [{"op": "add", "item": "Reine", "size": "L", "qty": 99}],
        "customer": {},
    })
    assert o.lines == []
    assert ("bad_qty", None) in notes


def test_phone_and_zone_normalisation():
    o = Order(restaurant="Pizza Aures")
    notes = apply(o, {
        "restaurant": "Pizza Aures",
        "ops": [],
        "customer": {
            "phone": "+213 550 11 22 33",
            "zone": "bouakal",
            "address": "cité 500",
        },
    })
    assert o.phone == "0550112233"
    assert o.zone == "Bouakal"
    assert notes == []


def test_bad_phone_and_zone_are_refused():
    o = Order(restaurant="Pizza Aures")
    notes = apply(o, {
        "restaurant": "Pizza Aures",
        "ops": [],
        "customer": {"phone": "123", "zone": "Alger"},
    })
    assert o.phone is None
    assert o.zone is None
    assert ("bad_phone", None) in notes
    assert any(code == "bad_zone" for code, _ in notes)


def test_ticket_schema_rejects_bad_phone():
    bad = {
        "restaurant": "Pizza Aures",
        "items": [{"item": "Reine", "size": "L", "qty": 1, "options": []}],
        "zone": "Batna centre",
        "address": "x",
        "phone": "123",
        "delivery_fee": 0,
        "total_da": 1300,
    }
    try:
        Ticket.model_validate(bad)
    except ValidationError:
        return
    raise AssertionError("Ticket accepted an invalid phone number")


def test_ticket_schema_rejects_item_not_on_menu():
    bad = {
        "restaurant": "Pizza Aures",
        "items": [{"item": "Sushi", "size": "L", "qty": 1, "options": []}],
        "zone": "Batna centre",
        "address": "x",
        "phone": "0550112233",
        "delivery_fee": 0,
        "total_da": 1300,
    }
    try:
        Ticket.model_validate(bad)
    except ValidationError:
        return
    raise AssertionError("Ticket accepted an item absent from the menu")


# ---------------------------------------------------------------- slot filling

def test_slot_order():
    o = Order()
    assert missing(o) == "restaurant"

    o.restaurant = "Pizza Aures"
    assert missing(o) == "items"

    o.lines = [line("Reine", "?")]
    assert missing(o) == "size"

    o.lines[0].size = "L"
    assert missing(o) == "zone"

    o.zone = "Batna centre"
    assert missing(o) == "address"

    o.address = "12 rue Didouche"
    assert missing(o) == "phone"

    o.phone = "0550112233"
    assert missing(o) is None


def test_unknown_quantity_blocks_before_zone():
    o = Order(restaurant="Pizza Aures", lines=[line("Reine", "L", 1)])
    o.lines[0].qty_known = False
    assert missing(o) == "qty"


def test_minimum_order():
    o = Order(
        restaurant="Pizza Aures",
        lines=[line("Margherita", "S", 1)],
        zone="Batna centre",
        address="x",
        phone="0550112233",
    )
    assert subtotal(o) == 600 < 800
    assert missing(o) == "min_order"


# ---------------------------------------------------------------- confirmation

def test_confirmation_rules():
    a = Assistant("full")
    a.persist = False
    a.order = full_order()
    a.confirming = True

    reply, trace = a.step("na3am")       # a darja yes, no LLM call
    assert trace.get("retrieved_context") == "(rule: confirmation)"
    assert len(a.saved) == 1
    assert a.saved[0]["total_da"] == 1300
    assert "confirm" in reply.lower() or "✅" in reply


def test_refusal_clears_confirmation():
    a = Assistant("full")
    a.persist = False
    a.order = full_order()
    a.confirming = True

    a.step("non")
    assert a.confirming is False
    assert a.saved == []


# ---------------------------------------------------------------- runner

def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"ok   {test.__name__}")
        except Exception as e:
            failed += 1
            print(f"FAIL {test.__name__}: {type(e).__name__}: {e}")

    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
