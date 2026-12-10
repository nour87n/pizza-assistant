# Pizza ordering assistant (Batna) — Generative AI mini-project

Hybrid design: **LLM understands** (JSON action) · **Python decides** (validation, slot filling, price, confirmation).

## Run (4 commands)

    pip install -r requirements.txt
    export LLM_API_KEY=...            # free Groq key (or run Ollama: LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=qwen2.5:7b)
    python app.py                     # demo UI
    python evaluate.py --mode both     # measures rag vs full-menu on tests/testset.json

## AI-assistance declaration

Code written with help of an AI assistant (Claude); all members can explain every file.

## Files

menus.py (corpus) · normalize.py (darja lexicon) · retriever.py (RAG) · order.py (schema, validation, price) · assistant.py (pipeline) · app.py (Gradio)

## Languages (requirement 7)

`i18n.py`: rule-based language detection (Arabic script > arabizi > French, so mixed messages work) + reply templates fr / dz (arabizi) / ar (Arabic script).

## Test set (tests/testset.json)

30 cases written BEFORE running the system: 15 menu questions (fr/darja/Arabic script/mixed, 1 unanswerable) + 15 scripted order conversations (7 with a modification).
`python build_testset.py` regenerates it; expected totals are computed from the raw menu, independently of the system.
Metrics: answer accuracy (all expected facts present), exact orders (restaurant+items+sizes+qty+options+zone+phone+total identical), invented prices (raw LLM vs shipped after the guard).

## Requirement checklist (2.1)

1 RAG over 3 restaurants incl. promotions (retriever.py, menus.py) · 2 slot filling: restaurant, items, size, QUANTITY, zone, address, phone (order.missing) ·
3 modifications: set_qty / set_size / set_options / remove (order.apply) · 4 Pydantic `Line` (validate_assignment) + `Ticket` schema, unknown item refused ·
5 totals only in order.py · 6 recap + explicit yes/no decided by Python rules (assistant.step) · 7 i18n.py (fr / arabizi / Arabic script / mixed)

## Groq setup (free API)

1. Create a key at https://console.groq.com/keys 2. `export LLM_API_KEY=gsk_...` (Windows: `set LLM_API_KEY=gsk_...`)
2. # `python app.py` 4. `python evaluate.py --mode both --sleep 2` (model: `export LLM_MODEL=llama-3.1-8b-instant` to compare two models = bonus)

# pizza-assistant
