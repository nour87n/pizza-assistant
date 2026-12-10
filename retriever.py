"""RAG: multilingual embeddings + cosine similarity (numpy), plus two explainable rules:
 1) if the customer names a restaurant, only that restaurant's chunks are searched (metadata filter);
 2) the INFO chunk (hours, delivery, promotions) of that restaurant is ALWAYS included."""
import numpy as np
from sentence_transformers import SentenceTransformer
from menus import chunks
from normalize import strip_accents

ALIASES = {"Pizza Aures": ["aures", "الاوراس", "الأوراس", "اوراس"],
           "Napoli Batna": ["napoli", "نابولي"],
           "El Medina Pizza": ["medina", "المدينة", "مدينة"]}

class Retriever:
    def __init__(self, k=6):
        self.k, self.data = k, chunks()
        self.m = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        self.E = self.m.encode([t for _, t in self.data], normalize_embeddings=True)

    def mentioned(self, query):
        q = strip_accents(query.lower())
        return [r for r, keys in ALIASES.items() if any(strip_accents(k) in q for k in keys)]

    def search(self, query, restaurant=None):
        wanted = [restaurant] if restaurant else self.mentioned(query)
        s = self.E @ self.m.encode([query], normalize_embeddings=True)[0]
        ranked = [i for i in np.argsort(-s) if not wanted or self.data[i][0] in wanted]
        info = [i for i, (r, t) in enumerate(self.data) if r in wanted and "INFO:" in t]
        idx = info + [i for i in ranked if i not in info][: self.k]
        return [self.data[i][1] for i in idx]