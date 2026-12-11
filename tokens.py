"""Rough context-size helpers used to fill the results sheet.

These are ESTIMATES (characters / 4), not API usage. Real prompt tokens are
recorded by evaluate.py from the provider response and stored in results.json.
"""
import json
from pathlib import Path

from menus import full_menu_text
from normalize import normalize
from retriever import Retriever

ROOT = Path(__file__).resolve().parent
cases = json.loads((ROOT / "tests" / "testset.json").read_text(encoding="utf-8"))

retriever = Retriever(6)
rag_sizes = [
    len("\n".join(retriever.search(normalize(q["question"])))) // 4
    for q in cases["questions"]
]

print(f"Full menu context: ~{len(full_menu_text()) // 4} tokens (chars/4)")
print(f"RAG context: ~{sum(rag_sizes) // len(rag_sizes)} tokens average (chars/4)")
