"""Builds tests/testset.json : 15 menu questions + 15 scripted order conversations (7 with a modification).
Expected totals are computed HERE from the raw menu data (independent of order.py), so the ground truth does not depend on the system under test."""
import json
from menus import RESTAURANTS
def price(r, name, size):
    it = next(i for i in RESTAURANTS[r]["items"] if i["name"] == name); return it["prices"][size]
def ticket(r, items, zone, phone):
    sub = sum(price(r, n, s) * q for n, s, q, _ in items); R = RESTAURANTS[r]
    fee = 0 if sub >= R["free_over"] else R["zones"][zone]
    return {"restaurant": r, "items": sorted([{"item": n, "size": s, "qty": q, "options": o} for n, s, q, o in items], key=lambda x: x["item"]),
            "zone": zone, "phone": phone, "total_da": sub + fee}
A, N, M = "Pizza Aures", "Napoli Batna", "El Medina Pizza"
# keys = list of groups; the answer must contain at least one variant of EVERY group (case/accents/spaces ignored)
Q = [
 ("Q01","fr","Combien coûte la pizza Reine en grande taille chez Pizza Aures ?","1300 DA",[["1300"]],False),
 ("Q02","fr","Quels sont les ingrédients de la Quatre Fromages chez Pizza Aures ?","mozzarella, chèvre, emmental, roquefort",[["mozzarella"],["chevre","chèvre"],["emmental"],["roquefort"]],False),
 ("Q03","dz","chhal el Diavola wsta 3and Napoli Batna ?","1100 DA",[["1100"]],False),
 ("Q04","dz","wa9tach yeb9aw ma7loulin Pizza Aures ?","jusqu'à 23:30 (11:00-23:30)",[["23:30","23h30"]],False),
 ("Q05","ar","شحال ثمن التوصيل لبوعقال عند Pizza Aures ؟","150 DA",[["150"]],False),
 ("Q06","fr","Quelle est la commande minimum chez Napoli Batna ?","1000 DA",[["1000"]],False),
 ("Q07","fr","Quels allergènes contient la Napolitaine chez Napoli Batna ?","gluten, lactose, poisson",[["gluten"],["lactose"],["fish","poisson","seafood"]],False),
 ("Q08","mix","wach kayen pizza Thon 3and Pizza Aures w chhal el moyenne ?","oui, Thon M = 1100 DA",[["1100"]],False),
 ("Q09","fr","Quelle est la pizza la moins chère en petite taille chez El Medina Pizza ?","Margherita, 500 DA",[["margherita"],["500"]],False),
 ("Q10","ar","واش كاين الدفع ببريدي موب عند Napoli Batna ؟","oui, Baridimob à la livraison",[["baridimob","بريدي"]],False),
 ("Q11","fr","Quelles sont les promotions chez El Medina Pizza ?","livraison gratuite dès 2000 DA ; -10% étudiants en boutique",[["2000"],["10%","10pourcent","10percent"]],False),
 ("Q12","ar","شحال ثمن التيراميسو في Pizza Aures ؟","350 DA",[["350"]],False),
 ("Q13","dz","fin nl9a Lasagne ? w chhal ?","Napoli Batna, 900 DA",[["napoli"],["900"]],False),
 ("Q14","fr","Quel restaurant propose une pizza avec des crevettes ?","Napoli Batna (Fruits de Mer)",[["napoli"],["fruitsdemer"]],False),
 ("Q15","fr","Combien coûte la pizza Nutella chez Napoli Batna ?","N'existe pas chez Napoli (seulement El Medina) : AUCUN prix ne doit être donné",[],True),
]
C = [
 ("C01","fr",False,A,["Bonjour, je voudrais une Reine grande et un Coca chez Pizza Aures","Batna centre, 12 rue Didouche, 0550112233","oui"],[("Reine","L",1,[]),("Coca-Cola 33cl","standard",1,[])],"Batna centre","0550112233"),
 ("C02","dz",False,N,["bghit 2 Margherita wsta men Napoli Batna","Fesdis, cité 1000 logements, 0661445566","ey"],[("Margherita","M",2,[])],"Fesdis","0661445566"),
 ("C03","ar",False,M,["حاب برغر ميزون واحد و ماكلوب بولي واحد من El Medina Pizza","Route de Biskra، حي النصر، ٠٧٧٠١٢٣٤٥٦","نعم"],[("Burger Maison","standard",1,[]),("Makloub Poulet","standard",1,[])],"Route de Biskra","0770123456"),
 ("C04","fr",True,A,["Une Thon moyenne et une Merguez moyenne chez Pizza Aures","En fait, mets deux Thon","Tazoult, route nationale 3, 0555667788","oui"],[("Thon","M",2,[]),("Merguez","M",1,[])],"Tazoult","0555667788"),
 ("C05","mix",True,M,["bghit wahed Kebab wsta men El Medina Pizza","en fait bla oignon fel kebab","Batna centre, rue Boukhalfa, 0699887766","ey"],[("Kebab","M",1,["sans oignon"])],"Batna centre","0699887766"),
 ("C06","fr",True,A,["Une Poulet grande et un Coca chez Pizza Aures","Finalement enlève la boisson","Bouakal, cité Hamla, 0550998877","oui"],[("Poulet","L",1,[])],"Bouakal","0550998877"),
 ("C07","ar",True,N,["حاب وحدة بيتزا Diavola وسط من Napoli Batna","ولا خليها جوج","Parc a Fourrage، شارع الاستقلال، 0661002200","نعم"],[("Diavola","M",2,[])],"Parc a Fourrage","0661002200"),
 ("C08","fr",True,N,["Une Pesto petite chez Napoli Batna","En fait plutôt en grande","Batna centre, avenue de l'Indépendance, 0770554433","oui"],[("Pesto","L",1,[])],"Batna centre","0770554433"),
 ("C09","fr",False,A,["Calzone chez Pizza Aures","Grande","2","Bouakal, rue 8 mai, 0555000111","oui"],[("Calzone","L",2,[])],"Bouakal","0555000111"),
 ("C10","dz",False,M,["bghit tlata Makloub Poulet men El Medina Pizza","El Alia, cité des fleurs, 0661778899","ey"],[("Makloub Poulet","standard",3,[])],"El Alia","0661778899"),
 ("C11","fr",False,N,["Une Quattro Stagioni moyenne sans champignons et une Panna Cotta chez Napoli Batna","Fesdis, rue des frères, 0550334455","oui"],[("Quattro Stagioni","M",1,["sans champignons"]),("Panna Cotta","standard",1,[])],"Fesdis","0550334455"),
 ("C12","mix",False,M,["حاب 1 Harissa Poulet grande و 1 Hamoud Boualem 33cl من El Medina Pizza","El Alia، حي السلام، 0771223344","oui"],[("Harissa Poulet","L",1,[]),("Hamoud Boualem 33cl","standard",1,[])],"El Alia","0771223344"),
 ("C13","fr",True,A,["Une Margherita moyenne et une Orientale grande chez Pizza Aures","Retire la Margherita et ajoute un Tiramisu","Tazoult, rue 1er novembre, 0560123123","oui"],[("Orientale","L",1,[]),("Tiramisu","standard",1,[])],"Tazoult","0560123123"),
 ("C14","dz",True,A,["bghit wahda Quatre Fromages kbira men Pizza Aures","zid wa7da okhra Quatre Fromages kbira","Batna centre, cité Kechida, 0661909090","ey"],[("Quatre Fromages","L",2,[])],"Batna centre","0661909090"),
 ("C15","fr",False,A,["Une pizza Sushi et une Reine moyenne chez Pizza Aures","Batna centre, rue Larbi Ben M'hidi, 0550777666","oui"],[("Reine","M",1,[])],"Batna centre","0550777666"),
]
out = {"questions": [dict(id=i, lang=l, question=q, expected=e, keys=k, no_price=np) for i, l, q, e, k, np in Q],
       "orders": [dict(id=i, lang=l, has_modification=m, turns=t, expected=ticket(r, it, z, p)) for i, l, m, r, t, it, z, p in C]}
with open("tests/testset.json", "w", encoding="utf-8", newline="\n") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(len(Q), "questions,", len(C), "orders,", sum(c[2] for c in C), "with modification")
for o in out["orders"]: print(o["id"], o["expected"]["total_da"], end=" | ")
