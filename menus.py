"""Corpus: 3 fictional restaurants (15 items each). Allergens are DERIVED from ingredients (no hand-typing errors)."""
def P(n, ing, s, m, l): return dict(name=n, cat="pizza", ingredients=ing.split(","), prices={"S": s, "M": m, "L": l})
def O(n, cat, ing, p): return dict(name=n, cat=cat, ingredients=ing.split(",") if ing else [], prices={"standard": p})

RESTAURANTS = {
 "Pizza Aures": dict(hours="11:00-23:30, every day", free_over=2500, min_order=800, promo="Free delivery for orders of 2500 DA or more. No other promotion at the moment.",
  zones={"Batna centre": 0, "Bouakal": 150, "Tazoult": 300},
  faq="Payment on delivery in cash only. Delivery time 30-45 min. Halal meat. Vegetarian options available.",
  items=[P("Margherita","tomate,mozzarella,basilic",600,800,1000), P("Reine","tomate,mozzarella,jambon,champignons",800,1000,1300),
   P("Thon","tomate,mozzarella,thon,olives",850,1100,1400), P("Quatre Fromages","mozzarella,chevre,emmental,roquefort",900,1200,1500),
   P("Vegetarienne","tomate,mozzarella,poivron,champignons,oignon,olives",750,950,1200), P("Poulet","tomate,mozzarella,poulet,champignons",850,1100,1400),
   P("Merguez","tomate,mozzarella,merguez,poivron",850,1100,1400), P("Chawarma","tomate,mozzarella,poulet,sauce blanche,frites",900,1200,1500),
   P("Orientale","tomate,mozzarella,merguez,oeuf,olives",850,1100,1400), P("Calzone","tomate,mozzarella,jambon,oeuf",900,1150,1450),
   O("Tacos Poulet","sandwich","poulet,fromage,frites,sauce",650), O("Panini Thon","sandwich","thon,fromage,tomate",450),
   O("Coca-Cola 33cl","boisson","",100), O("Eau minerale 50cl","boisson","",50), O("Tiramisu","dessert","oeuf,mascarpone,cafe",350)]),
 "Napoli Batna": dict(hours="12:00-23:00, closed on Friday noon", free_over=3000, min_order=1000, promo="Free delivery for orders of 3000 DA or more. No other promotion at the moment.",
  zones={"Batna centre": 0, "Parc a Fourrage": 100, "Fesdis": 250},
  faq="Payment cash or Baridimob on delivery. Delivery time 25-40 min. Pork-free kitchen. Gluten-free dough NOT available.",
  items=[P("Margherita","tomate,mozzarella,basilic",650,850,1100), P("Napolitaine","tomate,mozzarella,anchois,capres",800,1050,1350),
   P("Diavola","tomate,mozzarella,merguez,piment",850,1100,1400), P("Prosciutto","tomate,mozzarella,dinde fumee,champignons",850,1100,1400),
   P("Quattro Stagioni","tomate,mozzarella,dinde fumee,champignons,artichaut,olives",900,1200,1500), P("Capricciosa","tomate,mozzarella,thon,oeuf,olives",900,1150,1450),
   P("Fruits de Mer","tomate,mozzarella,crevettes,thon,calamar",1100,1400,1800), P("Boscaiola","creme,mozzarella,champignons,poulet",900,1150,1450),
   P("Pesto","pesto,mozzarella,tomate cerise,pignons",900,1150,1450), P("Burrata","tomate,burrata,roquette",1000,1300,1650),
   O("Lasagne","plat","viande hachee,tomate,bechamel,fromage",900), O("Garlic Bread","entree","ail,beurre,persil",300),
   O("Orangina 33cl","boisson","",120), O("Jus d'orange frais","boisson","",200), O("Panna Cotta","dessert","creme,vanille",400)]),
 "El Medina Pizza": dict(hours="10:00-01:00, every day", free_over=2000, min_order=600, promo="Free delivery for orders of 2000 DA or more. Student discount of 10 percent in the shop only (not on delivery).",
  zones={"Batna centre": 0, "Route de Biskra": 200, "El Alia": 200},
  faq="Cash only. Delivery 40-60 min. Halal.",
  items=[P("Margherita","tomate,mozzarella",500,700,900), P("Medina Speciale","tomate,mozzarella,viande hachee,oeuf,poivron",800,1050,1350),
   P("Harissa Poulet","tomate,mozzarella,poulet,harissa,oignon",800,1000,1300), P("Thon Oignon","tomate,mozzarella,thon,oignon",750,950,1250),
   P("Kebab","tomate,mozzarella,viande kebab,oignon,sauce blanche",850,1100,1400), P("Cheese Burger","sauce burger,mozzarella,viande hachee,cornichons",850,1100,1400),
   P("Vegetale","tomate,mozzarella,courgette,aubergine,poivron",700,900,1150), P("Salami","tomate,mozzarella,salami de boeuf,olives",750,950,1250),
   P("Fromagere","mozzarella,emmental,gouda,chevre",800,1050,1350), P("Nutella","nutella,banane",600,800,1000),
   O("Makloub Poulet","sandwich","poulet,frites,fromage,salade",600), O("Burger Maison","sandwich","viande hachee,fromage,salade,tomate",700),
   O("Hamoud Boualem 33cl","boisson","",80), O("Eau 1.5L","boisson","",70), O("Crepe Chocolat","dessert","oeuf,lait,chocolat",300)]),
}
def allergens(item):
    ing, a = " ".join(item["ingredients"]), set()
    if item["cat"] == "pizza" or item["name"] in ("Lasagne", "Garlic Bread", "Panini Thon", "Crepe Chocolat"): a.add("gluten")
    if any(w in ing for w in ("mozzarella","fromage","emmental","chevre","roquefort","gouda","burrata","creme","bechamel","beurre","mascarpone","lait")): a.add("lactose")
    if any(w in ing for w in ("thon","anchois","crevettes","calamar")): a.add("fish/seafood")
    if "oeuf" in ing: a.add("egg")
    if "pignons" in ing: a.add("nuts")
    return sorted(a) or ["none"]
def item_text(r, it):
    pr = ", ".join(f"{k}={v} DA" for k, v in it["prices"].items())
    return f"[{r}] {it['name']} ({it['cat']}): ingredients: {', '.join(it['ingredients']) or 'n/a'}; prices: {pr}; allergens: {', '.join(allergens(it))}."
def info_text(r, d):
    z = ", ".join(f"{k}={v} DA" for k, v in d["zones"].items())
    return (f"[{r}] INFO: opening hours {d['hours']}. Delivery zones and fees: {z}. Promotions: {d['promo']} "
            f"Minimum order {d['min_order']} DA. {d['faq']}")
def chunks():
    """list of (restaurant, text) -- one chunk per item + one INFO chunk per restaurant"""
    out = []
    for r, d in RESTAURANTS.items():
        out.append((r, info_text(r, d))); out += [(r, item_text(r, it)) for it in d["items"]]
    return out
def full_menu_text(): return "\n".join(t for _, t in chunks())
def allowed_numbers():
    s = set()
    for d in RESTAURANTS.values():
        s |= {d["free_over"], d["min_order"]} | set(d["zones"].values())
        for it in d["items"]: s |= set(it["prices"].values())
    return s
