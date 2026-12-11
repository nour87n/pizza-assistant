import json
from retriever import Retriever
from normalize import normalize
from menus import full_menu_text

ts = json.load(open("tests/testset.json"))
r = Retriever(6)

rag = [
    len("\n".join(r.search(normalize(q["question"])))) // 4
    for q in ts["questions"]
]

print("Full:", len(full_menu_text()) // 4)
print("RAG average:", sum(rag) // len(rag))