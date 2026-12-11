"""
Measures the 3 mandatory metrics on tests/testset.json
in RAG and Full (menu pasted) modes.

Metrics
-------
answer_accuracy : menu questions whose reply contains every expected key.
exact_orders    : conversations whose saved ticket equals the expected ticket.
invented prices : counted ONLY on the text the LLM produced, before the
                  price guard. Recaps are written by Python and legitimately
                  contain derived amounts (e.g. 2 x 850 = 1700 DA); counting
                  those as hallucinations was a measurement bug.
                  `raw` = LLM answers with an unknown price;
                  `shipped` = such prices that reached the customer (target 0).

Usage examples
--------------
python evaluate.py --mode both --k 6 --sleep 2
python evaluate.py --mode both --model qwen/qwen3.8-27b --out tests/results_qwen.json
"""

import argparse
import csv
import json
import re
import time

import llm
from assistant import Assistant, prices_in
from normalize import strip_accents

DEFAULT_RESULTS = "tests/results.json"
DEFAULT_FAILURES = "tests/failures.csv"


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


def add_usage(res, a):
    """Copy one assistant's LLM counters into the run totals."""
    res["tokens_prompt"] += a.tokens_prompt
    res["tokens_completion"] += a.tokens_completion
    res["llm_calls"] += a.llm_calls
    res["llm_seconds"] += a.llm_seconds
    res["invented_raw"] += a.invented
    res["invented_shipped"] += a.invented_shipped


def run(mode, ts, k, sleep, retriever=None):

    print(f"\nInitializing {mode.upper()} mode...", flush=True)

    if mode == "rag" and retriever is None:
        from retriever import Retriever
        retriever = Retriever(k)

    elif retriever:
        retriever.k = k

    res = dict(
        mode=mode,
        model=llm.current_model(),
        q_ok=0,
        o_ok=0,
        invented_raw=0,
        invented_shipped=0,
        tokens_prompt=0,
        tokens_completion=0,
        llm_calls=0,
        llm_seconds=0.0,
        provider_errors=[],
        fails=[],
    )

    t0 = time.time()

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

        try:
            reply, tr = a.step(q["question"])
        except Exception as e:  # provider failure: record it, do not hide it
            reply, tr = "", {}
            res["provider_errors"].append(
                dict(id=q["id"], error=f"{type(e).__name__}: {e}")
            )
            print(f"  provider error on {q['id']}: {e}", flush=True)

        time.sleep(sleep)

        ok = answer_ok(q, reply)

        res["q_ok"] += bool(ok)

        add_usage(res, a)

        if not ok:
            res["fails"].append(
                dict(
                    id=q["id"],
                    input=q["question"],
                    expected=q["expected"],
                    got=reply,
                    retrieved=tr.get("retrieved_context", "")[:400]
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

            try:
                reply, _ = a.step(u)
            except Exception as e:
                log.append(f"U: {u}\nA: [provider error] {e}")
                res["provider_errors"].append(
                    dict(id=c["id"], error=f"{type(e).__name__}: {e}")
                )
                print(f"  provider error on {c['id']}: {e}", flush=True)
                break

            log.append(f"U: {u}\nA: {reply}")

            time.sleep(sleep)

        add_usage(res, a)

        got = strip_ticket(a.saved[-1]) if a.saved else None

        ok = got == c["expected"]

        res["o_ok"] += bool(ok)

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
        avg_prompt_tokens=(
            round(res["tokens_prompt"] / res["llm_calls"])
            if res["llm_calls"] else 0
        ),
        avg_completion_tokens=(
            round(res["tokens_completion"] / res["llm_calls"])
            if res["llm_calls"] else 0
        ),
        avg_llm_seconds=(
            round(res["llm_seconds"] / res["llm_calls"], 2)
            if res["llm_calls"] else 0
        ),
        llm_seconds=round(res["llm_seconds"], 1),
        seconds=round(time.time() - t0)
    )

    print(f"\n{mode.upper()} evaluation completed!", flush=True)

    return res


def print_table(out):
    print("\n\n========== FINAL RESULTS ==========\n")

    header = (
        "| Mode | Answer accuracy | Exact orders | "
        "Invented (raw / shipped) | Provider errors | Time |"
    )
    print(header)
    print("|---|---|---|---|---|---|")

    for r in out:
        print(
            f"| {r['mode']} "
            f"| {r['answer_accuracy']} "
            f"| {r['exact_orders']} "
            f"| {r['invented_raw']} / {r['invented_shipped']} "
            f"| {len(r['provider_errors'])} "
            f"| {r['seconds']}s |"
        )

    print("\nLLM usage per run:")
    for r in out:
        print(
            f"  {r['mode']}: model={r['model']} "
            f"calls={r['llm_calls']} "
            f"avg_prompt_tokens={r['avg_prompt_tokens']} "
            f"avg_completion_tokens={r['avg_completion_tokens']} "
            f"avg_latency={r['avg_llm_seconds']}s"
        )

    if any(r["provider_errors"] for r in out):
        print(
            "\nWARNING: some cases hit a provider error and were counted as "
            "failures. Do not publish this run as a clean measurement."
        )


def save(out, results_path, failures_path):
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    with open(failures_path, "w", newline="", encoding="utf-8-sig") as f:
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
    print(f"- {results_path}")
    print(f"- {failures_path}")
    print("\nPick 3 interesting failures for your presentation.")


if __name__ == "__main__":

    p = argparse.ArgumentParser()

    p.add_argument("--mode", default="both", choices=["rag", "full", "both"])
    p.add_argument("--k", type=int, default=6)
    p.add_argument("--sleep", type=float, default=0)
    p.add_argument("--model", default=None,
                   help="pin one model for a reproducible run")
    p.add_argument("--out", default=DEFAULT_RESULTS)
    p.add_argument("--failures", default=DEFAULT_FAILURES)

    args = p.parse_args()

    if args.model:
        llm.set_model(args.model)

    with open("tests/testset.json", encoding="utf-8") as f:
        ts = json.load(f)

    out = []

    modes = ["rag", "full"] if args.mode == "both" else [args.mode]

    for m in modes:

        print(f"\n{'='*45}", flush=True)
        print(f"Starting {m.upper()} evaluation ({llm.current_model()})...", flush=True)
        print(f"{'='*45}", flush=True)

        out.append(run(m, ts, args.k, args.sleep))

    print_table(out)
    save(out, args.out, args.failures)
