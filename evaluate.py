
"""
Measures 3 mandatory metrics on tests/testset.json
in RAG and Full (menu pasted) modes.

Usage:
python evaluate.py --mode both --k 6 --sleep 2
"""

import json
import re
import time
import argparse
import csv

from assistant import Assistant, prices_in
from menus import allowed_numbers
from normalize import strip_accents


def norm(t):
    t = strip_accents(t.lower()).translate(
        str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    )
    t = re.sub(r"(?<=\d)[,.\s](?=\d{3}\b)", "", t)
    return re.sub(r"\s+", "", t)


def answer_ok(q, reply):
    if q["no_price"]:
        return not prices_in(reply)

    r = norm(reply)
    return all(any(norm(v) in r for v in g) for g in q["keys"])


def strip_ticket(t):
    return {
        k: t[k]
        for k in ("restaurant", "items", "zone", "phone", "total_da")
    }


def run(mode, ts, k, sleep, retriever=None):

    print(f"\nInitializing {mode.upper()} mode...", flush=True)

    if mode == "rag" and retriever is None:
        from retriever import Retriever
        retriever = Retriever(k)

    elif retriever:
        retriever.k = k

    res = dict(
        mode=mode,
        q_ok=0,
        o_ok=0,
        invented_raw=0,
        invented_shipped=0,
        fails=[]
    )

    t0 = time.time()
    allowed = allowed_numbers()

    # ---------------------------------
    # PART 1: Evaluate questions
    # ---------------------------------

    questions = ts["questions"]

    print(f"\nEvaluating {len(questions)} questions...", flush=True)

    for i, q in enumerate(questions, 1):

        print(
            f"[{mode.upper()}] Question {i}/{len(questions)}: {q['id']}",
            flush=True
        )

        a = Assistant(mode, retriever)
        a.persist = False

        reply, tr = a.step(q["question"])

        time.sleep(sleep)

        ok = answer_ok(q, reply)

        res["q_ok"] += ok

        res["invented_raw"] += a.invented

        res["invented_shipped"] += bool(
            prices_in(reply) - allowed
        )

        if not ok:
            res["fails"].append(
                dict(
                    id=q["id"],
                    input=q["question"],
                    expected=q["expected"],
                    got=reply,
                    retrieved=tr["retrieved_context"][:400]
                )
            )

    # ---------------------------------
    # PART 2: Evaluate orders
    # ---------------------------------

    orders = ts["orders"]

    print(f"\nEvaluating {len(orders)} orders...", flush=True)

    for i, c in enumerate(orders, 1):

        print(
            f"[{mode.upper()}] Order {i}/{len(orders)}: {c['id']}",
            flush=True
        )

        a = Assistant(mode, retriever)
        a.persist = False

        log = []

        for u in c["turns"]:

            reply, _ = a.step(u)

            log.append(f"U: {u}\nA: {reply}")

            time.sleep(sleep)

            res["invented_shipped"] += bool(
                prices_in(reply) - allowed
            )

        res["invented_raw"] += a.invented

        got = strip_ticket(a.saved[-1]) if a.saved else None

        ok = got == c["expected"]

        res["o_ok"] += ok

        if not ok:
            res["fails"].append(
                dict(
                    id=c["id"],
                    input=" / ".join(c["turns"]),
                    expected=json.dumps(
                        c["expected"], ensure_ascii=False
                    ),
                    got=json.dumps(
                        got, ensure_ascii=False
                    ) if got else "NO CONFIRMED ORDER",
                    retrieved="\n\n".join(log)
                )
            )

    # ---------------------------------
    # PART 3: Calculate results
    # ---------------------------------

    nq = len(questions)
    no = len(orders)

    res.update(
        answer_accuracy=f"{res['q_ok']}/{nq} = {res['q_ok']/nq:.0%}",
        exact_orders=f"{res['o_ok']}/{no} = {res['o_ok']/no:.0%}",
        seconds=round(time.time() - t0)
    )

    print(f"\n{mode.upper()} evaluation completed!", flush=True)

    return res


# =================================
# MAIN
# =================================

if __name__ == "__main__":

    p = argparse.ArgumentParser()

    p.add_argument("--mode", default="both")
    p.add_argument("--k", type=int, default=6)
    p.add_argument("--sleep", type=float, default=0)

    a = p.parse_args()

    # Load test set using UTF-8
    with open("tests/testset.json", encoding="utf-8") as f:
        ts = json.load(f)

    out = []

    # Run RAG and Full
    modes = ["rag", "full"] if a.mode == "both" else [a.mode]

    for m in modes:

        print(f"\n{'='*45}", flush=True)
        print(f"Starting {m.upper()} evaluation...", flush=True)
        print(f"{'='*45}", flush=True)

        out.append(run(m, ts, a.k, a.sleep))

    # ---------------------------------
    # PRINT RESULTS TABLE
    # ---------------------------------

    print("\n\n========== FINAL RESULTS ==========\n")

    print(
        "| Mode | Answer accuracy | Exact orders | "
        "Invented prices (raw / shipped) | Time |"
    )

    print("|---|---|---|---|---|")

    for r in out:

        print(
            f"| {r['mode']} "
            f"| {r['answer_accuracy']} "
            f"| {r['exact_orders']} "
            f"| {r['invented_raw']} / {r['invented_shipped']} "
            f"| {r['seconds']}s |"
        )

    # ---------------------------------
    # SAVE RESULTS
    # ---------------------------------

    with open("tests/results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # ---------------------------------
    # SAVE FAILURES
    # ---------------------------------

    with open(
        "tests/failures.csv",
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        w = csv.writer(f)

        w.writerow([
            "mode",
            "id",
            "input",
            "expected",
            "got",
            "context_or_transcript"
        ])

        for r in out:

            for x in r["fails"]:

                w.writerow([
                    r["mode"],
                    x["id"],
                    x["input"],
                    x["expected"],
                    x["got"],
                    x["retrieved"]
                ])

    print("\nEvaluation files saved:")
    print("- tests/results.json")
    print("- tests/failures.csv")
    print("\nPick 3 interesting failures for your presentation.")
