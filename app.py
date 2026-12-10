import html
import gradio as gr
from assistant import Assistant
from retriever import Retriever
from menus import RESTAURANTS

RET = Retriever()
A = {"rag": Assistant("rag", RET), "full": Assistant("full")}
LANG = {"fr": "🇫🇷 Français", "dz": "🇩🇿 Darija (arabizi)", "ar": "🇩🇿 Darija (عربية)"}
EMOJI = {"pizza": "🍕", "sandwich": "🌯", "boisson": "🥤", "dessert": "🍰", "plat": "🍝", "entree": "🥖"}

CSS = """
.gradio-container {background: linear-gradient(180deg,#fff7ed 0%,#ffedd5 100%) !important;}
#hero {background: linear-gradient(135deg,#ef4444,#f97316,#fbbf24); color:white; border-radius:20px;
       padding:22px 28px; box-shadow:0 8px 24px rgba(239,68,68,.25); margin-bottom:8px;}
#hero h1 {margin:0; font-size:2rem; color:white;}
#hero p {margin:6px 0 0 0; opacity:.95; font-size:1rem;}
#chat .message {unicode-bidi: plaintext; border-radius:16px !important; font-size:1rem;}
.chip {display:inline-block; padding:4px 12px; margin:2px 6px 8px 0; border-radius:999px; font-size:.85rem;
       background:#fff; border:1px solid #fdba74; color:#9a3412;}
.chip.wait {background:#fef3c7; border-color:#fbbf24;}
.chip.done {background:#dcfce7; border-color:#4ade80; color:#166534;}
.ticket {background:#fff; border-radius:18px; padding:18px 20px; border:2px dashed #fb923c; font-family:ui-monospace,Menlo,monospace;
         box-shadow:0 6px 18px rgba(0,0,0,.06);}
.ticket h3 {margin:0 0 8px 0; color:#c2410c;}
.ticket .row {display:flex; justify-content:space-between; gap:10px; padding:5px 0; border-bottom:1px dotted #fed7aa;}
.ticket .opt {color:#b45309; font-size:.8rem;}
.ticket .total {display:flex; justify-content:space-between; font-size:1.3rem; font-weight:700; color:#c2410c; padding-top:10px;}
.ticket .meta {color:#78716c; font-size:.85rem; margin-top:8px;}
.empty {text-align:center; color:#9a3412; padding:30px 10px;}
.banner-ok {background:#dcfce7; color:#166534; border-radius:12px; padding:8px 12px; margin-bottom:10px; font-weight:600;}
button.primary {border-radius:14px !important; font-weight:600 !important;}
"""

EMPTY = "<div class='ticket'><div class='empty'>🍕<br>Votre panier est vide.<br>Dites-moi ce que vous voulez manger !</div></div>"

def price_of(r, name, size):
    it = next(i for i in RESTAURANTS[r]["items"] if i["name"] == name)
    return it["prices"].get(size), EMOJI.get(it["cat"], "🍽️")

def render(tk, done=False):
    if not tk or not tk.get("restaurant"):
        return EMPTY
    rows = ""
    for l in tk["items"]:
        unit, em = price_of(tk["restaurant"], l["item"], l["size"])
        size = "" if l["size"] in ("standard", "?") else f" ({l['size']})"
        cost = f"{unit * l['qty']} DA" if unit else "…"
        opt = f"<div class='opt'>{html.escape(' · '.join(l['options']))}</div>" if l["options"] else ""
        rows += f"<div class='row'><div>{em} {l['qty']} × {html.escape(l['item'])}{size}{opt}</div><div>{cost}</div></div>"
    fee = tk.get("delivery_fee")
    fee_html = f"<div class='row'><div>🛵 Livraison ({html.escape(tk['zone'] or '')})</div><div>{fee} DA</div></div>" if fee is not None else ""
    total_html = f"<div class='total'><span>TOTAL</span><span>{tk['total_da']} DA</span></div>" if tk.get("total_da") else ""
    meta = ""
    if tk.get("address"): meta += f"📍 {html.escape(tk['address'])}<br>"
    if tk.get("phone"): meta += f"📞 {html.escape(tk['phone'])}"
    banner = "<div class='banner-ok'>✅ Commande confirmée et enregistrée !</div>" if done else ""
    return f"{banner}<div class='ticket'><h3>🧾 {html.escape(tk['restaurant'])}</h3>{rows}{fee_html}{total_html}<div class='meta'>{meta}</div></div>"

def status(a, done=False):
    s = f"<span class='chip'>🌍 {LANG[a.lang]}</span>"
    if done: s += "<span class='chip done'>✅ Confirmée</span>"
    elif a.confirming: s += "<span class='chip wait'>⏳ En attente de votre confirmation</span>"
    return s

def chat(msg, hist, mode):
    hist = hist or []
    if not msg or not msg.strip():
        a = A[mode]
        return hist, "", render(a_ticket(a)), status(a), {}, ""
    a = A[mode]
    n_before = len(a.saved)
    reply, trace = a.step(msg)
    done = len(a.saved) > n_before
    tk = a.saved[-1] if done else trace["basket"]
    hist = hist + [{"role": "user", "content": msg}, {"role": "assistant", "content": reply}]
    return hist, "", render(tk, done), status(a, done), trace["llm_json"], trace["retrieved_context"]

def a_ticket(a):
    from order import ticket
    return ticket(a.order)

def reset(mode):
    A[mode].reset()
    return [], EMPTY, status(A[mode]), {}, ""

with gr.Blocks(title="Pizza Assistant Batna", theme=gr.themes.Soft(primary_hue="orange", secondary_hue="red"), css=CSS) as ui:
    gr.HTML("<div id='hero'><h1>🍕 Pizza Batna — Assistant de commande</h1>"
            "<p>Parlez comme vous voulez : français, darija (arabizi ou عربية) ou un mélange des deux 🇩🇿 &nbsp;|&nbsp; "
            "Le total est calculé par Python, jamais par l'IA ✅</p></div>")
    with gr.Row():
        with gr.Column(scale=3):
            bot = gr.Chatbot(type="messages", height=440, elem_id="chat", show_label=False,
                             placeholder="👋 Salam ! Je prends votre commande. Essayez un exemple ci-dessous.")
            box = gr.Textbox(placeholder="bghit pizza reine kbira + 2 coca  |  حاب بيتزا ريين كبيرة  |  je veux une pizza…",
                             show_label=False, container=False)
            with gr.Row():
                send = gr.Button("Envoyer 🚀", variant="primary")
                new = gr.Button("Nouvelle commande 🔄")
            gr.Examples(label="✨ Essayez :", inputs=box, examples=[
                ["Quels sont les ingrédients de la Quatre Fromages chez Pizza Aures ?"],
                ["chhal el Diavola wsta 3and Napoli Batna ?"],
                ["شحال ثمن التوصيل لبوعقال عند Pizza Aures ؟"],
                ["Quelles sont les promotions chez El Medina Pizza ?"],
                ["bghit 2 Margherita wsta men Napoli Batna"],
                ["Une Reine grande et un Coca chez Pizza Aures"],
            ])
        with gr.Column(scale=2):
            stat = gr.HTML(status(A["rag"]))
            basket = gr.HTML(EMPTY)
            mode = gr.Radio(["rag", "full"], value="rag", label="🧠 Mode de contexte",
                            info="rag = recherche dans les menus · full = les 3 menus collés dans le prompt")
            with gr.Accordion("🔍 Sous le capot (pour la démo)", open=False):
                llmj = gr.JSON(label="Sortie JSON du LLM")
                ctx = gr.Textbox(label="Contexte envoyé au LLM", lines=8)

    outs = [bot, box, basket, stat, llmj, ctx]
    box.submit(chat, [box, bot, mode], outs)
    send.click(chat, [box, bot, mode], outs)
    new.click(reset, mode, [bot, basket, stat, llmj, ctx])

ui.launch()