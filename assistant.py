
"""
Pipeline per turn:
user msg -> (retrieve | full menu) -> LLM returns a JSON ACTION
-> Python validates, applies, prices -> reply.

The LLM never writes the basket, the total or the confirmation: Python does.
"""

import datetime
import json
import os
import re
import time

from pydantic import ValidationError

from i18n import detect, note, t
from llm import chat, last_usage
from menus import RESTAURANTS, allowed_numbers, full_menu_text
from normalize import normalize
from order import (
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
from prompts import SYSTEM


YES = {
    "oui", "ok", "daccord", "d'accord", "confirme",
    "confirmer", "yes", "ouais", "parfait", "saha",
    "tamam", "bien", "sur", "na3am", "naam", "sahit",
    "s7a", "مليح", "صحيح", "أكد", "اكد",
}

NO = {"non", "no", "nan"}


ALLOWED_OPS = {"add", "remove", "set_qty", "set_size", "set_options"}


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

        self.invented = 0          # LLM answers containing a price absent from the corpus
        self.invented_shipped = 0  # such prices that were NOT replaced by the guard (target 0)
        self.tokens_prompt = 0
        self.tokens_completion = 0
        self.llm_seconds = 0.0
        self.llm_calls = 0
        self.last_validation_error = None
        self.saved = []
        self.lang = "fr"

        self.reset()

    def reset(self):
        self.order = Order()
        self.confirming = False
        self.hist = []

    def guard(self, text):
        """Replace an LLM answer that quotes a price absent from the corpus.

        Only prices written with a currency token (DA/DZD/دج/دينار) are
        detected; a bare number is usually a quantity, so it is left alone.
        `invented` counts raw hallucinations, `invented_shipped` counts the
        ones the customer would actually see (target: 0).
        """
        bad = prices_in(text) - allowed_numbers()

        if not bad:
            return text

        self.invented += 1
        safe = t(self.lang, "price_guard")

        if prices_in(safe) - allowed_numbers():
            self.invented_shipped += 1

        return safe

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

        self.last_validation_error = None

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

            for op in d["ops"]:
                if not isinstance(op, dict) or op.get("op") not in ALLOWED_OPS:
                    raise ValueError(f"Invalid operation: {op!r}")

            if not isinstance(d["customer"], dict):
                raise ValueError("customer must be an object")

            if not isinstance(d["answer"], str):
                raise ValueError("answer must be a string")

            return d

        except (json.JSONDecodeError, ValueError, TypeError) as e:

            self.last_validation_error = f"{type(e).__name__}: {e}"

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
        started = time.perf_counter()
        raw = chat(conversation)
        self.llm_calls += 1
        self.llm_seconds += time.perf_counter() - started
        self.tokens_prompt += last_usage.get("prompt_tokens", 0)
        self.tokens_completion += last_usage.get("completion_tokens", 0)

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
                "context_text": ctx,
                "context_chars": len(ctx),
                "mode": self.mode,
                "llm_json": d,
                "validation_error": self.last_validation_error,
                "usage": dict(last_usage),
                "basket": ticket(self.order),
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
