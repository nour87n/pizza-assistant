
"""
Pipeline per turn:
user msg -> (retrieve | full menu) -> LLM returns a JSON ACTION
-> Python validates, applies, prices -> reply.

The LLM never writes the basket, the total or the confirmation: Python does.
"""

import os
import json
import re
import datetime

from pydantic import ValidationError

from menus import full_menu_text, allowed_numbers, RESTAURANTS
from order import (
    Order, Ticket, apply, missing, ticket, subtotal,
    unit, delivery_fee, total
)
from i18n import detect, t, note
from normalize import normalize
from llm import chat


SYSTEM = """You are the ordering assistant of 3 pizzerias in Batna.
Customers write in French, darja (arabizi or Arabic script) or a mix.

You do NOT compute totals and you NEVER invent prices:
copy prices only from the CONTEXT.
If the info is not in CONTEXT, say you don't know.

Reply with ONE JSON object:
{
  "intent": "question|order|confirm|cancel|other",
  "restaurant": "<restaurant name from CONTEXT or null>",
  "ops": [
    {
      "op": "add|remove|set_qty|set_size|set_options",
      "item": "<exact menu item name>",
      "size": "S|M|L|null",
      "qty": <int or null>,
      "remove_ingredients": []
    }
  ],
  "customer": {
    "address": null,
    "phone": null,
    "zone": null
  },
  "answer": "<short answer in customer's language, ONLY for questions/greetings; else empty>"
}

Rules:
- qty: a number, or an article meaning one
  (un/une/wahed/wahda/واحد/وحدة) = that number.
  If the customer names an item with NO number and NO article,
  qty = null (the system will ask).

- "actually make it two" / "ولا خليها جوج" =>
  set_qty (qty 2) on the item in the CURRENT BASKET.
  "add another one" => add.
  "remove the drink" => remove on the drink in the basket.

- "no onions" / "bla oignon" / "sans champignons" =>
  set_options with remove_ingredients ["oignon"]
  on the item already in the basket (NOT a new add).

- "change to large" / "plutôt en grande" =>
  set_size on the item in the basket.

- A reply that only gives a size or a number refers to
  the item in the basket that lacks it.

- Sizes: petite=S, moyenne=M, grande=L.
  Plain drinks/desserts: size null.

- customer.zone must be one of the restaurant's delivery zones.

- yes/oui/ey/نعم after a recap => intent confirm.
  Cancel everything => intent cancel.

Darja hints:
bghit/nheb/حاب=I want,
3tini=give me,
bla/بلا=without,
ma3a=with,
zouj/جوج=2,
tlata=3,
wahed=1,
kbira/كبيرة=L,
wsta/وسط=M,
sghira/صغيرة=S,
ey/نعم/waili=yes,
la/لا=no.

Write "answer" in the customer's language AND script
(see CUSTOMER LANGUAGE below).
Copy item names exactly as in CONTEXT.
"""


YES = {
    "oui", "ok", "daccord", "d'accord", "confirme",
    "confirmer", "yes", "ouais", "parfait", "saha",
    "tamam", "bien", "sur"
}

NO = {"non", "no", "nan"}


def prices_in(text):
    """Find numbers written as prices, e.g. 1300 DA or ١٣٠٠ دج."""

    text = text.translate(
        str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    )

    text = re.sub(
        r"(?<=\d)[,\s](?=\d{3}\b)",
        "",
        text
    )

    return {
        int(m)
        for m in re.findall(
            r"(\d+)\s*(?:DA|DZD|دج|دينار)",
            text,
            re.I
        )
    }


class Assistant:

    def __init__(self, mode="rag", retriever=None):
        self.mode = mode
        self.ret = retriever
        self.persist = True

        self.invented = 0
        self.saved = []
        self.lang = "fr"

        self.reset()

    def reset(self):
        self.order = Order()
        self.confirming = False
        self.hist = []

    def guard(self, text):
        """
        Anti-hallucination:
        every price in an LLM answer must exist in the menu.
        """

        if prices_in(text) - allowed_numbers():
            self.invented += 1
            return t(self.lang, "price_guard")

        return text

    def retr(self, text):
        return self.ret.search(
            normalize(text),
            self.order.restaurant
        )

    def _say(self, user, reply, trace):
        self.hist += [
            {"role": "user", "content": user},
            {"role": "assistant", "content": reply}
        ]

        return reply, trace

    def parse_action(self, raw):
        """
        Parse and validate the JSON action returned by the LLM.
        Always returns a dictionary with the expected basic fields.
        """

        try:
            d = json.loads(raw)

            if not isinstance(d, dict):
                raise ValueError(
                    f"Expected JSON object, got {type(d).__name__}"
                )

            required = {
                "intent",
                "ops",
                "customer",
                "answer"
            }

            missing_fields = required - set(d.keys())

            if missing_fields:
                raise ValueError(
                    f"Missing fields: {missing_fields}"
                )

            if d["intent"] not in {
                "question", "order", "confirm",
                "cancel", "other"
            }:
                raise ValueError("Invalid intent")

            if not isinstance(d["ops"], list):
                raise ValueError("ops must be a list")

            if not isinstance(d["customer"], dict):
                raise ValueError("customer must be an object")

            if not isinstance(d["answer"], str):
                raise ValueError("answer must be a string")

            return d

        except (json.JSONDecodeError, ValueError, TypeError) as e:

            print("\nInvalid LLM response:")
            print(repr(raw))
            print("Validation error:", e)

            return {
                "intent": "other",
                "restaurant": None,
                "ops": [],
                "customer": {},
                "answer": t(
                    self.lang,
                    "not_understood"
                )
            }

    def step(self, user):

        o = self.order
        self.lang = detect(user, self.lang)

        # Confirmation is handled by Python rules.
        if self.confirming:

            w = set(normalize(user).split())

            if w and w <= YES:
                return self._say(
                    user,
                    self.finalize(),
                    {
                        "retrieved_context": "(rule: confirmation)",
                        "llm_json": {},
                        "basket": ticket(o)
                    }
                )

            if w and w <= NO:
                self.confirming = False

                return self._say(
                    user,
                    t(self.lang, "what_change"),
                    {
                        "retrieved_context": "(rule: refusal)",
                        "llm_json": {},
                        "basket": ticket(o)
                    }
                )

        # Retrieve context or use the full menu.
        if self.mode == "full":
            ctx = full_menu_text()
        else:
            ctx = "\n".join(self.retr(user))

        language = {
            "fr": "French",
            "dz": "darja written in Latin letters (arabizi)",
            "ar": "Arabic script (darja/Arabic)"
        }.get(self.lang, "French")

        system_message = (
            SYSTEM
            + "\n\nCONTEXT:\n"
            + ctx
            + "\n\nCURRENT BASKET: "
            + json.dumps(
                ticket(o),
                ensure_ascii=False
            )
            + "\nCUSTOMER LANGUAGE: "
            + language
        )

        msgs = [
            {
                "role": "system",
                "content": system_message
            }
        ]

        conversation = (
            msgs
            + self.hist[-6:]
            + [{"role": "user", "content": user}]
        )

        # Ask the LLM for a JSON action.
        raw = chat(conversation)

        # Parse and validate the action.
        d = self.parse_action(raw)

        intent = d["intent"]
        before = json.dumps(ticket(o))

        # Apply operations using Python, never the LLM.
        notes = (
            apply(o, d)
            if intent != "cancel"
            else []
        )

        if json.dumps(ticket(o)) != before:
            self.confirming = False

        parts = [
            note(self.lang, c, a)
            for c, a in notes
        ]

        if intent == "cancel":

            self.reset()
            reply = t(self.lang, "cancelled")

        else:

            miss = missing(o)
            chatty = intent in ("question", "other")

            if chatty and d["answer"]:
                parts.append(
                    self.guard(d["answer"])
                )

            if miss and (not chatty or o.lines):
                parts.append(
                    self.ask(miss)
                )

            elif not miss and (not chatty or o.lines):

                parts.append(
                    self.recap()
                    + "\n\n"
                    + t(self.lang, "confirm_q")
                )

                self.confirming = True

            reply = "\n".join(
                p for p in parts if p
            )

        return self._say(
            user,
            reply,
            {
                "retrieved_context": (
                    ctx if self.mode == "rag"
                    else "(full menu pasted)"
                ),
                "llm_json": d,
                "basket": ticket(self.order)
            }
        )

    def finalize(self):
        """
        Schema validation (Pydantic Ticket)
        is the last gate before an order is saved.
        """

        try:
            tk = Ticket.model_validate(
                ticket(self.order)
            ).model_dump()

        except (ValidationError, KeyError):
            self.confirming = False
            return t(self.lang, "invalid_order")

        tk["time"] = datetime.datetime.now().isoformat(
            timespec="seconds"
        )

        self.saved.append(tk)

        if self.persist:
            with open(
                "orders.jsonl",
                "a",
                encoding="utf-8"
            ) as f:
                f.write(
                    json.dumps(
                        tk,
                        ensure_ascii=False
                    ) + "\n"
                )

        if self.persist and os.getenv("GOOGLE_SHEET_ID"):

            try:
                from sheets import save_order
                save_order(tk)

            except Exception as e:
                print("Google Sheets error:", e)

        self.reset()

        return t(self.lang, "confirmed")

    def recap(self):

        o = self.order
        L = self.lang

        rows = "\n".join(
            f"- {l.qty} x {l.item} ({l.size}) "
            f"{' '.join(l.options)} = "
            f"{unit(o, l) * l.qty} DA"
            for l in o.lines
        )

        return (
            f"{t(L, 'recap')}\n"
            f"{rows}\n"
            f"{t(L, 'sub')}: {subtotal(o)} DA | "
            f"{t(L, 'deliv')} ({o.zone}): "
            f"{delivery_fee(o)} DA | "
            f"**{t(L, 'total')}: {total(o)} DA**"
            f"\n{t(L, 'addr')}: {o.address} | "
            f"{t(L, 'tel')}: {o.phone}"
        )

    def ask(self, slot):

        o = self.order
        L = self.lang

        R = RESTAURANTS.get(
            o.restaurant or "",
            {}
        )

        names = lambda cond: ", ".join(
            l.item for l in o.lines if cond(l)
        )

        prompts = {
            "restaurant": lambda: t(
                L,
                "ask_restaurant",
                ", ".join(RESTAURANTS)
            ),

            "items": lambda: t(
                L,
                "ask_items"
            ),

            "size": lambda: t(
                L,
                "ask_size",
                names(lambda l: l.size == "?")
            ),

            "qty": lambda: t(
                L,
                "ask_qty",
                names(lambda l: not l.qty_known)
            ),

            "zone": lambda: t(
                L,
                "ask_zone",
                ", ".join(R.get("zones", {}))
            ),

            "address": lambda: t(
                L,
                "ask_address"
            ),

            "phone": lambda: t(
                L,
                "ask_phone"
            ),

            "min_order": lambda: t(
                L,
                "min_order",
                R.get("min_order")
            )
        }

        if slot not in prompts:
            raise ValueError(
                f"Unknown missing field: {slot}"
            )

        return prompts[slot]()
