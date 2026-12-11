"""Order state + Pydantic schemas + validation + price. ALL money is computed here, never by the LLM."""
import re
import difflib
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict, ValidationError, model_validator
from menus import RESTAURANTS
from normalize import strip_accents

class Line(BaseModel):                      # a basket line; validate_assignment => even `line.qty = 99` is checked
    model_config = ConfigDict(validate_assignment=True)
    item: str; size: Literal["S", "M", "L", "standard", "?"]; qty: int = Field(ge=1, le=20)
    qty_known: bool = True; options: list[str] = []
class Order(BaseModel):
    restaurant: Optional[str] = None; lines: list[Line] = []
    zone: Optional[str] = None; address: Optional[str] = None; phone: Optional[str] = None

class TicketItem(BaseModel):
    item: str; size: Literal["S", "M", "L", "standard"]; qty: int = Field(ge=1, le=20); options: list[str] = []
class Ticket(BaseModel):                    # FINAL JSON schema: an order is saved only if it validates
    restaurant: str; items: list[TicketItem] = Field(min_length=1); zone: str; address: str
    phone: str = Field(pattern=r"^0[567]\d{8}$"); delivery_fee: int = Field(ge=0); total_da: int = Field(gt=0)
    @model_validator(mode="after")
    def items_exist_on_menu(self):
        menu = {i["name"]: i for i in RESTAURANTS[self.restaurant]["items"]}
        for it in self.items:
            if it.item not in menu or it.size not in menu[it.item]["prices"]: raise ValueError(f"{it.item}/{it.size} not on menu")
        return self

def _clean(t): return " ".join(re.findall(r"[a-z0-9]+", strip_accents(t.lower())))
def _close(x, choices, cutoff=0.72):
    if not x: return None
    n = {_clean(c): c for c in choices}; x = _clean(x)
    if x in n: return n[x]
    sub = [c for k, c in n.items() if x in k or k in x]
    if len(sub) == 1: return sub[0]
    m = difflib.get_close_matches(x, n.keys(), 1, cutoff); return n[m[0]] if m else None
def find_item(o, name):
    items = RESTAURANTS[o.restaurant]["items"]; n = _close(name, [i["name"] for i in items])
    return next((i for i in items if i["name"] == n), None)

OPS = {"add", "remove", "set_qty", "set_size", "set_options"}

def apply(o: Order, d: dict) -> list:
    """Apply LLM-PROPOSED operations after VALIDATION. Returns (code, arg) notes for anything refused."""
    notes = []
    r = _close(d.get("restaurant"), RESTAURANTS)
    if r and not o.restaurant: o.restaurant = r
    elif r and r != o.restaurant and o.lines: notes.append(("one_restaurant", o.restaurant))
    for op in d.get("ops") or []:
        if not o.restaurant: notes.append(("choose_restaurant", None)); break
        kind = op.get("op")
        if kind not in OPS:
            notes.append(("bad_op", kind)); continue
        it = find_item(o, op.get("item"))
        if not it: notes.append(("not_on_menu", (op.get("item"), o.restaurant))); continue          # item absent from menu => refused
        sizes = it["prices"]; sz = op.get("size")
        sz = list(sizes)[0] if len(sizes) == 1 else (sz.upper() if sz and sz.upper() in sizes else None)
        q = op.get("qty"); known = q is not None; qty = q if known else 1
        opts = []
        for x in op.get("remove_ingredients") or []:                                                  # "no onions": ingredient must exist in the item
            c = _close(x, it["ingredients"], 0.7)
            if c: opts.append(f"sans {c}")
            else: notes.append(("no_ingredient", (x, it["name"])))
        opts = sorted(set(opts))
        same = [l for l in o.lines if l.item == it["name"] and (sz is None or l.size == sz)]
        try:
            if kind == "add":
                m = next((l for l in same if l.options == opts and l.size != "?"), None)
                if m and known: m.qty += qty
                elif not m: o.lines.append(Line(item=it["name"], size=sz or "?", qty=qty, qty_known=known, options=opts))
            elif kind == "remove": o.lines = [l for l in o.lines if l not in same]
            elif kind == "set_qty" and known:
                if qty <= 0: o.lines = [l for l in o.lines if l not in same]
                else:
                    for l in same: l.qty, l.qty_known = qty, True
            elif kind == "set_size" and sz:
                for l in o.lines:
                    if l.item == it["name"]: l.size = sz
            elif kind == "set_options":
                for l in same: l.options = sorted(set(l.options) | set(opts))
        except ValidationError: notes.append(("bad_qty", None))
    c = d.get("customer") or {}
    if c.get("phone"):
        p = str(c["phone"]).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        p = re.sub(r"[\s.\-+()]", "", p); p = "0" + p[3:] if p.startswith("213") else p
        if re.fullmatch(r"0[567]\d{8}", p): o.phone = p
        else: notes.append(("bad_phone", None))
    if c.get("address"): o.address = c["address"]
    if c.get("zone") and o.restaurant:
        z = _close(c["zone"], RESTAURANTS[o.restaurant]["zones"], 0.6)
        if z: o.zone = z
        else: notes.append(("bad_zone", ", ".join(RESTAURANTS[o.restaurant]["zones"])))
    return notes

def unit(o, l): return find_item(o, l.item)["prices"].get(l.size, 0)
def subtotal(o): return sum(unit(o, l) * l.qty for l in o.lines)
def delivery_fee(o):
    if not (o.restaurant and o.zone): return None
    R = RESTAURANTS[o.restaurant]; return 0 if subtotal(o) >= R["free_over"] else R["zones"][o.zone]
def total(o): f = delivery_fee(o); return None if f is None else subtotal(o) + f

def missing(o):
    """Slot filling: the first missing field becomes the next question."""
    if not o.restaurant: return "restaurant"
    if not o.lines: return "items"
    if any(l.size == "?" for l in o.lines): return "size"
    if any(not l.qty_known for l in o.lines): return "qty"
    if not o.zone: return "zone"
    if not o.address: return "address"
    if not o.phone: return "phone"
    if subtotal(o) < RESTAURANTS[o.restaurant]["min_order"]: return "min_order"
    return None

def ticket(o):
    return {"restaurant": o.restaurant, "items": [{"item": l.item, "size": l.size, "qty": l.qty, "options": l.options} for l in sorted(o.lines, key=lambda x: x.item)],
            "zone": o.zone, "address": o.address, "phone": o.phone, "delivery_fee": delivery_fee(o), "total_da": total(o)}
