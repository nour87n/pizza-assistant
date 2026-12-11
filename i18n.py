"""Language layer. Detection is RULE-BASED (explainable, testable); replies use templates in 3 languages:
fr = French | dz = darja in Latin letters (arabizi) | ar = darja/Arabic in Arabic script.  Mixed messages are handled by priority: ar > dz > fr."""
import re
ARABIZI = {"bghit","bghite","nheb","theb","thab","wach","chhal","ch7al","kayen","kayn","3andkom","3tini","3ayet","ma3a","bla","bsah","zouj","zoudj","wahed","wahda","tlata",
           "tleta","rb3a","khamsa","ey","eh","waili","tawsil","3lach","saha","sahit","bezzaf","chnou","chnouwa","kifech","fin","wakt","dyal","ta3","mte3","kbira","sghira","wsta","hab","habb","3afak","3lah","beh","yak","walou","mazal","s7a"}
FRENCH = {"je","veux","voudrais","une","un","le","la","les","avec","sans","oui","non","merci","bonjour","salut","combien","quelle","quel","quels","est","et","de","du","des","pour","commande","taille","adresse","svp","plait","ajoute","ajoutez","enleve","supprime","finalement","vous","avez","livraison","horaires","ouvert","grande","petite","moyenne","boisson"}
def detect(text, prev="fr"):
    if re.search(r"[\u0600-\u06FF]", text): return "ar"
    words = re.findall(r"[a-z0-9']+", text.lower())
    if any(w in ARABIZI or re.fullmatch(r"[a-z]*[2357-9][a-z]+|[a-z]+[2357-9][a-z]*", w) for w in words): return "dz"
    return "fr" if any(w in FRENCH for w in words) else prev   # no clear French word (address, phone, "ok"): keep the conversation language

T = {
 "fr": dict(ask_restaurant="Dans quel restaurant commandez-vous ? ({})", ask_items="Que souhaitez-vous commander ?", ask_size="Quelle taille (S / M / L) pour : {} ?",
   ask_zone="Quelle est votre zone de livraison ? ({})", ask_address="Quelle est votre adresse exacte ?", ask_phone="Quel est votre numéro de téléphone ?",
   min_order="Commande minimum : {} DA. Voulez-vous ajouter quelque chose ?", recap="Récapitulatif :", sub="Sous-total", deliv="Livraison", total="TOTAL", addr="Adresse", tel="Tél",
   confirm_q="Confirmez-vous la commande ? (oui / non)", confirmed="✅ Commande confirmée ! Elle arrive bientôt.", cancelled="Commande annulée.",
   not_understood="Je n'ai pas compris, pouvez-vous reformuler ?", price_guard="Je ne trouve pas ce prix dans le menu, je préfère ne pas me tromper.",
   not_on_menu="« {} » n'est pas au menu de {}.", one_restaurant="Une commande = un seul restaurant ({}).", choose_restaurant="Choisissez d'abord un restaurant.",
   bad_phone="Numéro invalide (format : 05/06/07XXXXXXXX).", bad_zone="Zone non desservie. Zones : {}"),
 "dz": dict(ask_restaurant="Fi anou restaurant theb tcommandi ? ({})", ask_items="Wach theb tcommandi ?", ask_size="Anahi taille (S / M / L) l : {} ?",
   ask_zone="Fin theb nwaslek ? (zone : {})", ask_address="Chnouwa l3enwan taw3ek bedbt ?", ask_phone="Chnouwa numéro téléphone taw3ek ?",
   min_order="Aqal commande houwa {} DA. Theb tzid 7aja ?", recap="Molakhas :", sub="Sous-total", deliv="Tawsil", total="TOTAL", addr="3enwan", tel="Tel",
   confirm_q="Tconfirmi la commande ? (ey / la)", confirmed="✅ Commande confirmée ! Twaslek 9rib.", cancelled="Commande annulée.",
   not_understood="Mafhemtech, 3awed men fadlek.", price_guard="Mal9itech had le prix fel menu, maneb9ach nghalet.",
   not_on_menu="« {} » makach fel menu ta3 {}.", one_restaurant="Commande wa7da = restaurant wa7ed ({}).", choose_restaurant="Akhtar restaurant l'awel.",
   bad_phone="Numéro machi s7i7 (05/06/07XXXXXXXX).", bad_zone="Had zone manwaslouhach. Zones : {}"),
 "ar": dict(ask_restaurant="في أي مطعم تحب تطلب؟ ({})", ask_items="واش حاب تطلب؟", ask_size="أي حجم (S / M / L) لـ : {} ؟",
   ask_zone="وين نوصلك؟ (المنطقة : {})", ask_address="شنو هو عنوانك بالضبط؟", ask_phone="شنو هو رقم هاتفك؟",
   min_order="أقل طلب هو {} دج. تحب تزيد حاجة؟", recap="ملخص الطلب :", sub="المجموع الفرعي", deliv="التوصيل", total="المجموع", addr="العنوان", tel="الهاتف",
   confirm_q="تأكد الطلب؟ (نعم / لا)", confirmed="✅ تم تأكيد الطلب! يوصلك قريب.", cancelled="تم إلغاء الطلب.",
   not_understood="ما فهمتش، عاود من فضلك.", price_guard="ما لقيتش هذا السعر في القائمة، ما نحبش نغلط.",
   not_on_menu="« {} » ما كاينش في قائمة {}.", one_restaurant="الطلب الواحد = مطعم واحد ({}).", choose_restaurant="اختر مطعم أولا.",
   bad_phone="رقم غير صحيح (05/06/07XXXXXXXX).", bad_zone="منطقة غير مغطاة. المناطق : {}"),
}
def t(lang, key, *a): return T[lang][key].format(*a)
def note(lang, code, arg):
    if isinstance(arg, tuple): return t(lang, code, *arg)
    return t(lang, code, arg) if arg is not None and "{}" in T[lang][code] else t(lang, code)

T["fr"].update(ask_qty="Combien de : {} ?", what_change="D'accord, que souhaitez-vous modifier ?", no_ingredient="« {} » n'est pas un ingrédient de {}.", bad_qty="Quantité invalide (de 1 à 20).", invalid_order="Commande invalide, vérifions ensemble.", bad_op="Opération non reconnue : {}.", llm_error="Le service IA est momentanément indisponible. Réessayez dans quelques instants.")
T["dz"].update(ask_qty="Chhal men : {} ?", what_change="Behi, wach theb tbeddel ?", no_ingredient="« {} » machi men les ingrédients ta3 {}.", bad_qty="Quantité machi s7i7a (men 1 l 20).", invalid_order="Commande machi s7i7a, nrâj3ouha m3ak.", bad_op="Operation machi m3roufa : {}.", llm_error="Service IA machi disponible daba. 3awed 9rib.")
T["ar"].update(ask_qty="شحال من : {} ؟", what_change="مليح، واش تحب تبدل؟", no_ingredient="« {} » ماشي من مكونات {}.", bad_qty="الكمية غير صحيحة (من 1 إلى 20).", invalid_order="الطلب غير صحيح، نراجعوه معاك.", bad_op="عملية غير معروفة: {}.", llm_error="خدمة الذكاء الاصطناعي غير متاحة حاليا. أعد المحاولة بعد قليل.")
