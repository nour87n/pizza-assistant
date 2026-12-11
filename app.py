import html
import time

import gradio as gr

import llm
from assistant import Assistant
from i18n import t
from menus import RESTAURANTS
from order import ticket
from retriever import Retriever

RET = Retriever()
A = {"rag": Assistant("rag", RET), "full": Assistant("full")}
LANG = {"fr": "Français", "dz": "Darija (arabizi)", "ar": "Darija (عربية)"}
MODE_LABEL = {"rag": "RAG", "full": "Full-menu"}
EMOJI = {"pizza": "🍕", "sandwich": "🌯", "boisson": "🥤", "dessert": "🍰", "plat": "🍝", "entree": "🥖"}

# --------------------------------------------------------------------------- #
# Design: one accent colour, neutral surfaces, light + dark.
# To re-theme, only change the variables in :root / .dark.
# --------------------------------------------------------------------------- #
CSS = """
:root {
  --bg:#f6f6f4; --surface:#ffffff; --surface-2:#f1f1ee; --border:#e4e4df;
  --text:#18181b; --muted:#71717a;
  --accent:#e4572e; --accent-ink:#ffffff; --accent-soft:#fdeee9;
  --ok:#15803d; --ok-soft:#ecf8f0;
  --warn:#b45309; --warn-soft:#fdf5e6;
  --err:#b91c1c; --err-soft:#fdecec;
  --info:#1d4ed8; --info-soft:#eaf0fe;
  --radius:14px;
}
.dark, body.dark {
  --bg:#0f0f11; --surface:#18181b; --surface-2:#232327; --border:#2e2e33;
  --text:#f4f4f5; --muted:#a1a1aa;
  --accent:#ff7a4d; --accent-ink:#1a0d08; --accent-soft:#2a1710;
  --ok:#4ade80; --ok-soft:#10231a;
  --warn:#fbbf24; --warn-soft:#2a2210;
  --err:#f87171; --err-soft:#2c1415;
  --info:#7aa2ff; --info-soft:#121c33;
}
.gradio-container {background:var(--bg) !important; max-width:1280px !important;}
footer {display:none !important;}

/* Header */
#top {display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap;
      padding:6px 4px 14px 4px;}
#top .brand {display:flex; align-items:center; gap:12px;}
#top .logo {width:42px; height:42px; border-radius:12px; background:var(--accent); display:grid; place-items:center;
            font-size:1.4rem;}
#top h1 {margin:0; font-size:1.25rem; font-weight:700; color:var(--text); letter-spacing:-.01em;}
#top p {margin:2px 0 0 0; font-size:.85rem; color:var(--muted);}
#top .pill {font-size:.78rem; color:var(--muted); border:1px solid var(--border); background:var(--surface);
            padding:6px 12px; border-radius:999px;}

/* Chat */
#chat {border:1px solid var(--border) !important; border-radius:var(--radius) !important; background:var(--surface) !important;}
#chat .message {unicode-bidi:plaintext; border-radius:12px !important; font-size:.97rem; line-height:1.5;}
#msgbox textarea, #msgbox input {border-radius:12px !important;}

/* Cards */
.card {background:var(--surface); border:1px solid var(--border); border-radius:var(--radius); padding:16px 18px;}
.section-title {font-size:.72rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:var(--muted);
                margin:0 0 10px 0;}

/* Chips */
.chips {display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px;}
.chip {display:inline-flex; align-items:center; gap:6px; padding:4px 10px; border-radius:999px; font-size:.78rem;
       background:var(--surface); border:1px solid var(--border); color:var(--text);}
.chip::before {content:""; width:7px; height:7px; border-radius:50%; background:var(--muted);}
.chip.done {color:var(--ok); border-color:var(--ok); background:var(--ok-soft);}
.chip.done::before {background:var(--ok);}
.chip.wait {color:var(--warn); border-color:var(--warn); background:var(--warn-soft);}
.chip.wait::before {background:var(--warn);}
.chip.err {color:var(--err); border-color:var(--err); background:var(--err-soft);}
.chip.err::before {background:var(--err);}

/* Alerts */
.alert {border-radius:12px; padding:10px 14px; margin-bottom:12px; font-size:.88rem; border:1px solid; border-left-width:4px;}
.alert b {display:block; margin-bottom:2px;}
.alert .hint {margin-top:2px; opacity:.9;}
.alert details {margin-top:6px; font-size:.78rem;}
.alert code {white-space:pre-wrap; word-break:break-word;}
.alert.err {background:var(--err-soft); border-color:var(--err); color:var(--err);}
.alert.warn {background:var(--warn-soft); border-color:var(--warn); color:var(--warn);}
.alert.info {background:var(--info-soft); border-color:var(--info); color:var(--info);}

/* Ticket */
.ticket {background:var(--surface); border:1px solid var(--border); border-top:4px solid var(--accent);
         border-radius:var(--radius); padding:16px 18px; color:var(--text);}
.ticket h3 {margin:0 0 10px 0; font-size:1rem; color:var(--text);}
.ticket .row {display:flex; justify-content:space-between; gap:12px; padding:7px 0; border-bottom:1px solid var(--border);
              font-size:.92rem;}
.ticket .opt {color:var(--muted); font-size:.78rem; margin-top:2px;}
.ticket .total {display:flex; justify-content:space-between; align-items:baseline; padding-top:12px;
                font-size:1.25rem; font-weight:700;}
.ticket .total span:last-child {color:var(--accent);}
.ticket .meta {color:var(--muted); font-size:.82rem; margin-top:10px; line-height:1.6;}
.empty {text-align:center; color:var(--muted); padding:22px 8px; font-size:.9rem; line-height:1.6;}
.empty .big {font-size:1.8rem; display:block; margin-bottom:6px;}
.banner-ok {background:var(--ok-soft); color:var(--ok); border:1px solid var(--ok); border-radius:10px;
            padding:8px 12px; margin-bottom:10px; font-weight:600; font-size:.88rem;}

/* Pipeline */
.pipe {display:flex; flex-direction:column;}
.pipe .step {display:flex; gap:12px; align-items:flex-start; padding:9px 0; border-bottom:1px solid var(--border);}
.pipe .step:last-of-type {border-bottom:none;}
.pipe .ic {flex:0 0 22px; height:22px; border-radius:50%; display:grid; place-items:center; font-size:.72rem; font-weight:700;
           background:var(--surface-2); color:var(--muted);}
.pipe .step.ok .ic {background:var(--ok-soft); color:var(--ok);}
.pipe .step.warn .ic {background:var(--warn-soft); color:var(--warn);}
.pipe .step.err .ic {background:var(--err-soft); color:var(--err);}
.pipe .lbl {font-weight:600; font-size:.9rem; color:var(--text);}
.pipe .det {color:var(--muted); font-size:.82rem; margin-top:1px;}
.pipe .step.skip .lbl {color:var(--muted); font-weight:500;}
.pipe .foot {color:var(--muted); font-size:.74rem; padding-top:8px;}
.det {color:var(--muted); font-size:.85rem;}

/* Retrieved context */
.ctx-head {font-weight:600; font-size:.88rem; color:var(--text); margin-bottom:8px;}
.ctx-scroll {max-height:340px; overflow-y:auto; padding-right:4px;}
.chunk {background:var(--surface-2); border-left:3px solid var(--accent); border-radius:8px; padding:8px 10px;
        margin-bottom:8px; font-size:.8rem; color:var(--text); white-space:pre-wrap; word-break:break-word;
        unicode-bidi:plaintext;}
.chunk .n {color:var(--accent); font-weight:700; margin-right:6px;}

button.primary {font-weight:600 !important; border-radius:12px !important;}
"""

EMPTY = (
    "<div class='ticket'><div class='empty'><span class='big'>🧾</span>"
    "Votre panier est vide.<br><span dir='auto'>El panier ta3ek khawi — dites-moi ce que vous voulez manger.</span>"
    "</div></div>"
)
EMPTY_PIPE = "<div class='det'>En attente d'un message. Le détail du traitement apparaîtra ici.</div>"
EMPTY_CTX = "<div class='det'>Aucun contexte envoyé pour l'instant.</div>"


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #
def explain_error(e):
    """Map a raw exception to (kind, title, hint)."""
    name = type(e).__name__
    low = f"{name} {e}".lower()
    if "timeout" in low or "timed out" in low:
        return ("timeout", "Le modèle met trop de temps à répondre",
                "Réessayez dans quelques secondes. Le mode RAG envoie un contexte plus court.")
    if any(k in low for k in ("401", "403", "api key", "api_key", "apikey", "unauthorized", "authentication", "permission")):
        return ("auth", "Clé API invalide ou manquante",
                "Vérifiez la variable d'environnement de la clé du fournisseur LLM, puis relancez l'application.")
    if any(k in low for k in ("429", "rate limit", "ratelimit", "quota", "too many requests")):
        return ("rate", "Limite de requêtes atteinte",
                "Attendez une minute avant de renvoyer un message, ou changez de modèle/fournisseur.")
    if any(k in low for k in ("connection", "connect", "network", "dns", "unreachable", "ssl", "503", "502", "500")):
        return ("network", "Impossible de joindre le fournisseur LLM",
                "Vérifiez votre connexion Internet. Le service peut être temporairement indisponible.")
    if any(k in low for k in ("json", "validation", "schema", "decode")):
        return ("parse", "La réponse du modèle n'est pas exploitable",
                "Reformulez votre message. Le panier n'a pas été modifié.")
    return ("unknown", "Erreur inattendue",
            "Le panier n'a pas été modifié. Réessayez ou cliquez sur « Nouvelle commande ».")


def alert(kind, title, hint="", details=""):
    """kind: err | warn | info."""
    if not title:
        return ""
    det = (
        f"<details><summary>Détails techniques</summary><code>{html.escape(details)}</code></details>"
        if details else ""
    )
    hint_html = f"<div class='hint'>{html.escape(hint)}</div>" if hint else ""
    return f"<div class='alert {kind}'><b>{html.escape(title)}</b>{hint_html}{det}</div>"


# --------------------------------------------------------------------------- #
# Basket / ticket
# --------------------------------------------------------------------------- #
def price_of(r, name, size):
    it = next(i for i in RESTAURANTS[r]["items"] if i["name"] == name)
    return it["prices"].get(size), EMOJI.get(it["cat"], "🍽️")


def render(tk, done=False):
    if not tk or not tk.get("restaurant"):
        return EMPTY
    rows = ""
    for line in tk["items"]:
        unit, em = price_of(tk["restaurant"], line["item"], line["size"])
        size = "" if line["size"] in ("standard", "?") else f" ({line['size']})"
        cost = f"{unit * line['qty']} DA" if unit else "…"
        opt = f"<div class='opt'>{html.escape(' · '.join(line['options']))}</div>" if line["options"] else ""
        rows += (
            f"<div class='row'><div>{em} {line['qty']} × {html.escape(line['item'])}{size}{opt}</div>"
            f"<div>{cost}</div></div>"
        )
    fee = tk.get("delivery_fee")
    fee_html = (
        f"<div class='row'><div>🛵 Livraison ({html.escape(tk['zone'] or '')})</div><div>{fee} DA</div></div>"
        if fee is not None else ""
    )
    total_html = (
        f"<div class='total'><span>Total</span><span>{tk['total_da']} DA</span></div>"
        if tk.get("total_da") else ""
    )
    meta = ""
    if tk.get("address"):
        meta += f"📍 {html.escape(tk['address'])}<br>"
    if tk.get("phone"):
        meta += f"📞 {html.escape(tk['phone'])}"
    banner = "<div class='banner-ok'>Commande confirmée et enregistrée</div>" if done else ""
    return (
        f"{banner}<div class='ticket'><h3>{html.escape(tk['restaurant'])}</h3>"
        f"{rows}{fee_html}{total_html}<div class='meta'>{meta}</div></div>"
    )


# --------------------------------------------------------------------------- #
# Status chips
# --------------------------------------------------------------------------- #
def status(a, done=False, trace=None):
    s = f"<span class='chip'>{LANG.get(a.lang, a.lang)}</span>"
    s += f"<span class='chip'>Mode {MODE_LABEL.get(a.mode, a.mode)}</span>"
    if trace:
        if trace.get("error"):
            s += "<span class='chip err'>Erreur LLM</span>"
        else:
            chars = trace.get("context_chars")
            if chars:
                s += f"<span class='chip'>{chars} car. de contexte</span>"
            if trace.get("validation_error"):
                s += "<span class='chip err'>JSON invalide</span>"
            elif trace.get("llm_json"):
                s += "<span class='chip done'>JSON valide</span>"
    if done:
        s += "<span class='chip done'>Confirmée</span>"
    elif a.confirming:
        s += "<span class='chip wait'>En attente de confirmation</span>"
    return f"<div class='chips'>{s}</div>"


# --------------------------------------------------------------------------- #
# AI processing panel
# --------------------------------------------------------------------------- #
def _tokens(usage):
    usage = usage or {}
    pin = usage.get("prompt_tokens", usage.get("input_tokens"))
    pout = usage.get("completion_tokens", usage.get("output_tokens"))
    total = usage.get("total_tokens")
    if total is None and (pin is not None or pout is not None):
        total = (pin or 0) + (pout or 0)
    return pin, pout, total


GLYPH = {"ok": "✓", "err": "✕", "warn": "!", "skip": "–"}


def _step(state, label, detail=""):
    det = f"<div class='det'>{detail}</div>" if detail else ""
    return (
        f"<div class='step {state}'><div class='ic'>{GLYPH[state]}</div>"
        f"<div><div class='lbl'>{label}</div>{det}</div></div>"
    )


def _chunks(text):
    return [c.strip() for c in (text or "").split("\n\n") if c.strip()]


def pipeline_panel(a, trace=None, error=None, elapsed=None):
    if not trace and not error:
        return EMPTY_PIPE
    trace = trace or {}
    steps = [_step("ok", "Langue détectée", html.escape(LANG.get(a.lang, a.lang)))]

    chars = trace.get("context_chars", 0)
    if a.mode == "rag":
        n = len(_chunks(trace.get("context_text", "")))
        det = f"{n} extrait(s) · {chars} caractères" if chars else "Aucun extrait récupéré"
        steps.append(_step("ok" if chars else "warn", "Récupération (RAG)", det))
    else:
        steps.append(_step("ok", "Contexte complet", f"Les 3 menus en entier · {chars} caractères"))

    if error:
        steps.append(_step("err", "Appel du modèle", html.escape(error)))
        steps.append(_step("skip", "Validation JSON", "Non exécutée"))
        steps.append(_step("skip", "Calcul Python", "Non exécuté (panier inchangé)"))
    else:
        pin, pout, total = _tokens(trace.get("usage"))
        bits = [html.escape(str(llm.current_model()))]
        if total is not None:
            bits.append(f"{total} tokens (↑ {pin if pin is not None else '?'} / ↓ {pout if pout is not None else '?'})")
        if elapsed is not None:
            bits.append(f"{elapsed:.1f} s")
        steps.append(_step("ok", "Appel du modèle", " · ".join(bits)))

        verr = trace.get("validation_error")
        action = trace.get("llm_json") or {}
        if verr:
            steps.append(_step("err", "Validation JSON", f"Échec : {html.escape(str(verr))}"))
        elif action:
            name = action.get("action") or action.get("intent") or "action"
            steps.append(_step("ok", "Validation JSON", f"Valide · action : <b>{html.escape(str(name))}</b>"))
        else:
            steps.append(_step("skip", "Validation JSON", "Aucune action structurée renvoyée"))

        bk = trace.get("basket") or {}
        if bk.get("total_da"):
            steps.append(_step("ok", "Calcul Python", f"Total calculé côté code : <b>{bk['total_da']} DA</b>"))
        else:
            steps.append(_step("skip", "Calcul Python", "Pas de total à calculer pour ce message"))

    foot = "<div class='foot'>Trace observable du pipeline, pas le raisonnement privé du modèle.</div>"
    return f"<div class='pipe'>{''.join(steps)}{foot}</div>"


def trace_panel(trace, a):
    trace = trace or {}
    return {
        "mode": a.mode,
        "model": llm.current_model(),
        "language": LANG.get(a.lang, a.lang),
        "context_chars": trace.get("context_chars", 0),
        "validation_ok": not trace.get("validation_error") and not trace.get("error"),
        "validation_error": trace.get("validation_error"),
        "error": trace.get("error"),
        "llm_action": trace.get("llm_json", {}),
        "usage": trace.get("usage", {}),
    }


# --------------------------------------------------------------------------- #
# Retrieved information
# --------------------------------------------------------------------------- #
def context_view(a, trace=None):
    text = (trace or {}).get("context_text", "")
    if not text:
        return EMPTY_CTX
    chunks = _chunks(text)
    if a.mode == "rag":
        head = f"{len(chunks)} extrait(s) récupéré(s) · {len(text)} caractères envoyés au LLM"
    else:
        head = f"Menus complets · {len(text)} caractères envoyés au LLM"
    body = "".join(
        f"<div class='chunk'><span class='n'>#{i}</span>{html.escape(c[:700])}{'…' if len(c) > 700 else ''}</div>"
        for i, c in enumerate(chunks[:15], 1)
    )
    more = f"<div class='det'>… et {len(chunks) - 15} autre(s) bloc(s)</div>" if len(chunks) > 15 else ""
    return f"<div class='ctx-head'>{head}</div><div class='ctx-scroll'>{body}{more}</div>"


# --------------------------------------------------------------------------- #
# Handlers  (outputs order: bot, box, basket, stat, notice, pipe, llmj, ctx)
# --------------------------------------------------------------------------- #
def chat(msg, hist, mode):
    hist = hist or []
    a = A[mode]

    if not msg or not msg.strip():
        return (
            hist, "", render(ticket(a.order)), status(a),
            alert("info", "Message vide", "Écrivez ce que vous voulez commander, ou choisissez un exemple."),
            EMPTY_PIPE, {}, EMPTY_CTX,
        )

    n_before = len(a.saved)
    t0 = time.perf_counter()

    try:
        reply, trace = a.step(msg)
    except Exception as e:  # provider down, bad key, timeout after retries...
        kind, title, hint = explain_error(e)
        reply = t(a.lang, "llm_error")
        trace = {"error": f"{type(e).__name__}: {e}"}
        hist = hist + [
            {"role": "user", "content": msg},
            {"role": "assistant", "content": reply},
        ]
        return (
            hist, "", render(ticket(a.order)), status(a, trace=trace),
            alert("err", title, hint, trace["error"]),
            pipeline_panel(a, trace, error=title, elapsed=time.perf_counter() - t0),
            trace_panel(trace, a), EMPTY_CTX,
        )

    elapsed = time.perf_counter() - t0
    done = len(a.saved) > n_before
    tk = a.saved[-1] if done else (trace.get("basket") or ticket(a.order))
    hist = hist + [
        {"role": "user", "content": msg},
        {"role": "assistant", "content": reply},
    ]

    notice = ""
    if trace.get("validation_error"):
        notice = alert(
            "warn", "La réponse du modèle n'était pas un JSON valide",
            "Le panier n'a pas été modifié. Reformulez ou renvoyez votre message.",
            str(trace["validation_error"]),
        )
    elif a.mode == "rag" and not trace.get("context_chars"):
        notice = alert(
            "warn", "Aucun extrait de menu trouvé",
            "Précisez le restaurant ou le plat, ou passez en mode « full » pour envoyer les 3 menus.",
        )

    return (
        hist, "", render(tk, done), status(a, done, trace), notice,
        pipeline_panel(a, trace, elapsed=elapsed), trace_panel(trace, a), context_view(a, trace),
    )


def reset(mode):
    A[mode].reset()
    return [], EMPTY, status(A[mode]), "", EMPTY_PIPE, {}, EMPTY_CTX


def switch_mode(mode):
    # Each mode owns its own basket. Reset both so the demo never shows a
    # conversation from one mode with the basket of another.
    had_content = any(x.order for x in A.values())
    for assistant in A.values():
        assistant.reset()
    msg = f"Mode {MODE_LABEL[mode]} activé."
    if had_content:
        msg += " La conversation et le panier ont été réinitialisés."
    gr.Info(msg)
    return (
        [], "", EMPTY, status(A[mode]),
        alert("info", msg, "Chaque mode a son propre panier : repartez d'une nouvelle commande."),
        EMPTY_PIPE, {}, EMPTY_CTX,
    )


theme = gr.themes.Base(
    primary_hue=gr.themes.colors.orange,
    secondary_hue=gr.themes.colors.stone,
    neutral_hue=gr.themes.colors.stone,
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    radius_size=gr.themes.sizes.radius_lg,
)

with gr.Blocks(title="Pizza Assistant Batna", theme=theme, css=CSS) as ui:
    gr.HTML(
        "<div id='top'>"
        "<div class='brand'><div class='logo'>🍕</div>"
        "<div><h1>Pizza Batna</h1>"
        "<p>Assistant de commande · français, darija (arabizi ou عربية) ou un mélange des deux</p></div></div>"
        "<div class='pill'>Le total est calculé par Python, jamais par l'IA</div>"
        "</div>"
    )
    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            bot = gr.Chatbot(
                type="messages", height=480, elem_id="chat", show_label=False,
                placeholder="Salam ! Je prends votre commande. Essayez un exemple ci-dessous.",
            )
            box = gr.Textbox(
                elem_id="msgbox",
                placeholder="bghit pizza reine kbira + 2 coca  |  حاب بيتزا ريين كبيرة  |  je veux une pizza…",
                show_label=False, container=False,
            )
            with gr.Row():
                send = gr.Button("Envoyer", variant="primary", scale=3)
                new = gr.Button("Nouvelle commande", scale=2)
            gr.Examples(label="Exemples", inputs=box, examples=[
                ["Quels sont les ingrédients de la Quatre Fromages chez Pizza Aures ?"],
                ["chhal el Diavola wsta 3and Napoli Batna ?"],
                ["شحال ثمن التوصيل لبوعقال عند Pizza Aures ؟"],
                ["Quelles sont les promotions chez El Medina Pizza ?"],
                ["bghit 2 Margherita wsta men Napoli Batna"],
                ["Une Reine grande et un Coca chez Pizza Aures"],
            ])
        with gr.Column(scale=2):
            stat = gr.HTML(status(A["rag"]))
            notice = gr.HTML("")
            basket = gr.HTML(EMPTY)
            mode = gr.Radio(
                [("RAG · recherche ciblée", "rag"), ("Full-menu · 3 menus dans le prompt", "full")],
                value="rag", label="Mode de contexte",
                info="Changer de mode réinitialise la commande.",
            )
            with gr.Tabs():
                with gr.Tab("Traitement IA"):
                    pipe = gr.HTML(EMPTY_PIPE)
                with gr.Tab("Contexte récupéré"):
                    ctx = gr.HTML(EMPTY_CTX)
                with gr.Tab("JSON brut"):
                    llmj = gr.JSON(label="Trace du pipeline")

    outs = [bot, box, basket, stat, notice, pipe, llmj, ctx]
    box.submit(chat, [box, bot, mode], outs)
    send.click(chat, [box, bot, mode], outs)
    new.click(reset, mode, [bot, basket, stat, notice, pipe, llmj, ctx])
    mode.change(switch_mode, mode, outs)

ui.launch()