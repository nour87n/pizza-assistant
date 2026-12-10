"""Tiny darja/arabizi -> French lexicon. Used ONLY to help retrieval; the LLM still reads the original message."""
import re, unicodedata

LEX = {
    # Prices and quantities
    "ch7al": "combien prix",
    "chhal": "combien prix",
    "combien": "combien prix",
    "bghit": "je veux",
    "nheb": "je veux",
    "3tini": "donne moi",
    "zouj": "2",
    "zoudj": "2",
    "jوج": "2",
    "جوج": "2",
    "tlata": "3",
    "ثلاثة": "3",
    "wahed": "1",
    "wahda": "1",
    "واحد": "1",

    # Questions and expressions
    "kayen": "il y a",
    "kayn": "il y a",
    "3andkom": "avez vous",
    "3lach": "pourquoi",
    "chnou": "quoi",
    "wach": "quoi",
    "bsah": "mais",
    "ma3a": "avec",
    "bla": "sans",
    "bلا": "sans",
    "بلا": "sans",
    "3afak": "svp",

    # Yes / No
    "ayh": "oui",
    "ey": "oui",
    "waili": "oui",
    "نعم": "oui",
    "اي": "oui",
    "la": "non",
    "لا": "non",

    # Pizza sizes
    "kbira": "grande L",
    "كبيرة": "grande L",
    "sghira": "petite S",
    "صغيرة": "petite S",
    "wsta": "moyenne M",
    "وسط": "moyenne M",

    # Restaurant and menu
    "بيتزا": "pizza",
    "مشروب": "boisson",
    "حلويات": "dessert",
    "مكونات": "ingredients",
    "حساسية": "allergenes",

    # Delivery and contact
    "tawsil": "livraison",
    "livraison": "livraison",
    "توصيل": "livraison",
    "وين": "zone livraison",
    "عنوان": "adresse",
    "رقم": "telephone",

    # Opening hours
    "wa9t": "horaire heure",
    "وقت": "horaire",
    "فتح": "horaire",
    "يفتح": "horaire",
    "ouverts": "horaires",
    "wa9tach": "quand horaire heure ouverture",
    "ma7loulin": "ouvert horaire",
    "ma7loul": "ouvert horaire",
    "yeb9aw": "ouvert horaire",
    "yekhdem": "ouvert horaire",
    "tekhdmou": "ouvert horaire",
    "yeb9a": "ouvert horaire",
    "tefta7": "ouvre horaire",
    "yesker": "ferme horaire",
    "yeghle9": "ferme horaire",

    # Prices
    "سعر": "prix",
    "ثمن": "prix",
    "بكم": "combien prix",
    "شحال": "combien prix",

    # Other
    "ta3": "de",
    "mte3": "de",
    "dyal": "de",
    "حاب": "je veux",
}

def strip_accents(s): return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
def normalize(t):
    t = strip_accents(t.lower()).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return " ".join(LEX.get(w, w) for w in re.findall(r"[\w']+", t))
