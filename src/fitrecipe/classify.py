"""Decide quais receitas são fitness e quais etiquetas cada uma recebe."""
import re

from .nutrients import rich_tags
from .nutrition import BY_NAME, matches, norm

LOW_GI, LOW_GL = 55, 10  # limites usuais de baixo índice glicêmico e, por porção, de baixa carga glicêmica
_LEGUMES = {"lentil", "chickpea", "dried chickpeas", "chickpea flour", "black beans", "beans", "split peas", "peas"}
_BY_FOOD = {"whey": "p-whey", "ground turkey": "p-peru", "turkey": "p-peru", "beef": "p-bovina", "ground beef": "p-bovina",
            "pork": "p-suina", "ground pork": "p-suina", "bacon": "p-suina", "ham": "p-suina", "sausage": "p-suina", "lamb": "p-cordeiro",
            **{f: "p-leguminosas" for f in _LEGUMES}, **{f: "p-soja" for f in ("tofu", "tempeh", "edamame", "miso", "soy milk")},
            **{f: "p-frango" for f in ("chicken", "chicken breast", "chicken thigh", "ground chicken")}}
_BY_FLAG = {"f": "p-peixe", "s": "p-frutos-do-mar", "e": "p-ovos", "d": "p-laticinios", "n": "p-castanhas", "p": "p-castanhas"}
_SNACK = re.compile(r"\b(snacks?|lanches?|bars?|barrinhas?|balls?|bolinhas?|bites?|muffins?|shakes?|smoothies?|vitaminas?|dips?|cookies?|chips|appetizers?|crepioca|"
                    r"energy|pudding|mousse|parfait|hummus|jerky|wraps?|toast|popcorn)\b")


def protein_types(by_food):
    """Fontes que respondem por 25% ou mais da proteína da receita."""
    total, share = sum(by_food.values()), {}
    for name, g in by_food.items():
        kind = _BY_FOOD.get(name) or next((_BY_FLAG[c] for c in BY_NAME[name]["flags"] if c in _BY_FLAG), None)
        if name in ("chia", "flaxseed", "sesame seeds", "tahini", "sunflower seeds", "pumpkin seeds"):
            kind = "p-castanhas"
        if kind:
            share[kind] = share.get(kind, 0) + g
    return [k for k, g in sorted(share.items(), key=lambda x: -x[1]) if total and g / total >= .25]


_IN_TITLE = [(re.compile(rf"(?<!mock )(?<!faux )(?<!no )(?<!like )(?<!not )\b(?:{rx})\b(?! (?:stock|broth|bouillon|flavou?r\w*|seasoning|spices?|rub|marinade|sauce|gravy|dip|free|fried steak|oil|noodles?\b.*ramen))"), k) for rx, k in (
    ("chickens?|frangos?", "p-frango"), ("turkeys?|peru", "p-peru"), ("beef|veal|brisket|sirloin|flank steak|bovina", "p-bovina"), ("pork|ham|suina|porco", "p-suina"), ("lamb|mutton|cordeiro", "p-cordeiro"),
    ("fish|salmon|tuna|cod|tilapia|halibut|trout|sardines?|mackerel|snapper|haddock|swordfish|catfish|peixe|salmao|atum|bacalhau", "p-peixe"),
    ("shrimps?|prawns?|scallops?|crab|lobster|mussels|clams?|squid|calamari|camarao|camaroes", "p-frutos-do-mar"), ("tofu|tempeh", "p-soja"))]


def title_proteins(title):
    """Proteínas que o nome do prato anuncia. A lista de ingredientes da fonte às vezes omite o item principal."""
    t = re.sub(r"[-_/]", " ", norm(title))
    return [] if re.search(r"\b(vegan|vegetarian|meatless|veggie|mock|faux|vegana|vegetariana)\b", t) else [k for rx, k in _IN_TITLE if rx.search(t)]


_MEAT = re.compile(r"\b(meat|poultry|seafood|fish|beef|pork|chicken|turkey|veal|duck|goose|rabbit|venison|liver|kidneys|tripe|oxtail|prosciutto|salami|pepperoni|lobster|oyster|eel|trout|mackerel|bass|snapper|catfish|caviar|roe|carne|pato|figado|snail|frog)\b")
_GLUTEN = re.compile(r"\b(wheat|flour|bread|semolina|seitan|spelt|rye|malt|phyllo|filo|pastry|crackers?|biscuits?|cookies?|trigo|centeio)\b")
_NOT_GLUTEN = re.compile(r"\b(rice|corn|almond|coconut|chickpea|gram|tapioca|potato|cassava|oat|buckwheat|gluten[- ]free) flour\b|buckwheat")


_HARAM = re.compile(r"\b(pork|bacon|ham|hams|prosciutto|pancetta|salami|pepperoni|chorizo|sausages?|lard|hot ?dogs?|gelatine?|jell-?o|marshmallows?|porco|presunto|linguica|toucinho|banha|"
                    r"wines?|beer|ale|lager|stout|sherry|sake|mirin|brandy|cognac|rum|vodka|whiske?y|bourbon|tequila|gin|vermouth|marsala|liqueur|liquor|"
                    r"kahlua|amaretto|champagne|port|cider|vinho|cerveja|cachaca|conhaque)\b(?! vinegar)")
_COURSE = [("drink", r"smoothies?|shakes?|juice|drinks?|beverages?|lemonade|punch|lattes?|tea|coffee|cocktails?|vitaminas?|suco"), ("soup", r"soups?|stews?|chowders?|bisque|gumbo|broth|gazpacho|borscht|chili|sopas?|caldo|ensopado"),
           ("salad", r"salads?|slaw|coleslaw|saladas?|tabbouleh|tabouli"), ("breakfast", r"breakfast|pancakes?|waffles?|omelett?e?s?|oatmeal|porridge|granola|frittatas?|scrambled|muesli|french toast|brunch|cafe da manha|crepioca"),
           ("bread", r"breads?|rolls?|biscuits|scones?|focaccia|buns?|muffins?|naan|paes|pao|tortillas"), ("dessert", r"desserts?|cakes?|cookies?|pies?|brownies?|puddings?|ice cream|sorbet|cheesecake|tarts?|mousse|candy|fudge|crisp|cobbler|sobremesa|parfait|bolo"),
           ("sauce", r"sauces?|dips?|dressings?|salsa|chutney|spreads?|gravy|marinades?|hummus|pesto|relish|molho|condiment"), ("snack", r"snacks?|lanche|appetizers?|bars?|balls|bites|nachos|popcorn|chips"),
           ("side", r"side|sides|vegetables?|potato(?:es)?|rice|green beans|asparagus|acompanhamento")]
_COURSE = [(k, re.compile(rf"\b(?:{rx})\b")) for k, rx in _COURSE]


def category(title, hint="", protein=0):
    """Tipo de prato, pelo título e depois pela categoria da fonte."""
    for text in (norm(title), norm(hint or "")):
        for kind, rx in _COURSE:
            if rx.search(text) and not (kind in ("side", "bread", "sauce") and protein >= 20):
                return kind
    return "main" if protein >= 12 else "side"


def tags(ingredients, nutri, minutes=None, about="", margin=1, method=""):
    n, out = nutri["per_serving"], []
    if n:
        kcal = max(n["kcal"], 1)
        if n["protein"] >= 20 and n["protein"] * 4 / kcal >= .2:
            out.append("alta-proteina")
        n = {**n, "fiber": n.get("fiber") or 0}
        if n["carbs"] - n["fiber"] <= 15 and kcal >= 80:
            out.append("low-carb")
        if n["fat"] <= 10 and n["fat"] * 9 / kcal <= .3:  # 30% das calorias é o teto usual de "low fat"
            out.append("pouca-gordura")
        if kcal <= 400:
            out.append("leve")
        if n["carbs"] >= 30 and n["fat"] <= 10 and n["fiber"] <= 8 and kcal <= 450:
            out.append("pre-treino")
        if n["protein"] >= 20 and n["carbs"] >= 25 and n["fat"] <= 18:
            out.append("pos-treino")
        if kcal <= 300 and n["protein"] >= 10 and n["protein"] * 4 / kcal >= .2 and _SNACK.search(norm(about)):
            out.append("snack-proteico")
        gi, net = nutri.get("gi"), n["carbs"] - n["fiber"]
        gl = glycemic_load(n, gi)
        if gi is not None and gi <= LOW_GI and net >= 5:  # com quase nenhum carboidrato o índice não diz nada
            out.append("baixo-indice-glicemico")
        if net <= LOW_GL or gl is not None and gl <= LOW_GL:  # o índice nunca passa muito de 100: 10 g de carboidrato já garantem carga baixa
            out.append("baixa-carga-glicemica")
        out += rich_tags(n, margin)
    # Restrições só quando TODOS os ingredientes foram reconhecidos: errar aqui pode fazer mal a alguém.
    if nutri["all_recognised"]:
        # O título também conta: "Fish Tacos" sem peixe na lista é uma lista incompleta.
        flags = nutri["flags"] + "".join(f["flags"] for _, _, f, _ in matches(re.sub(r"\b\w+[- ]free\b", " ", norm(about))))
        text = norm(" ; ".join([*ingredients, about]))
        meat = set("mfs") & set(flags) or _MEAT.search(text)
        if not meat:
            out.append("vegetariana")
            if not set("deh") & set(flags):
                out.append("vegana")
        if "g" not in flags and not _GLUTEN.search(_NOT_GLUTEN.sub(" ", text)):
            out.append("sem-gluten")
        if "d" not in flags:
            out.append("sem-lactose")
        if "z" not in flags:
            out.append("sem-acucar")
        if not _HARAM.search(text + " " + norm(method)):
            out.append("sem-porco-alcool")
    if minutes and minutes <= 30:
        out.append("rapida")
    return out


def glycemic_load(n, gi):
    """Carga glicêmica de uma porção: índice x gramas de carboidrato disponível / 100. None quando o índice é desconhecido."""
    return None if gi is None else round(gi * max(0.0, n["carbs"] - (n.get("fiber") or 0)) / 100, 1)


def priority(n, gi=None):
    """0 a 100: a ordem padrão da lista. Mais proteína, menos gordura e carboidrato que sobe pouco a glicemia.

    Índice desconhecido conta como médio (60), para a falta de dado não virar vantagem."""
    kcal = max(n["kcal"], 1)
    get = lambda k: n.get(k) or 0
    s = 38.0
    s += min(28, n["protein"] * 4 / kcal * 60) + min(12, n["protein"] * .3)
    s -= min(26, max(0, n["fat"] * 9 / kcal - .15) * 60) + min(8, max(0, n["fat"] - 10) * .5)
    s -= min(8, max(0, get("satfat") * 9 / kcal - .06) * 80)
    net = max(0.0, n["carbs"] - get("fiber"))
    load = (gi or 60) * net / 100
    s += 12 - min(28, load * .9)
    s += (55 - (gi or 60)) * .2 * min(1, net / 25)
    s += min(8, get("fiber") * .8)
    s -= min(10, max(0, get("sugar") * 4 / kcal - .15) * 40) + min(15, max(0, kcal - 600) / 15)
    return round(max(0, min(100, s)), 1)


def fit_score(n):
    """0 a 100. Premia proteína e fibra por caloria; desconta açúcar, gordura saturada e porção pesada."""
    if not n:
        return None
    kcal = max(n["kcal"], 1)
    s = 45
    s += min(30, n["protein"] * 4 / kcal * 90)
    s += min(15, (n.get("fiber") or 0) / kcal * 1000 * .6)
    s -= min(25, max(0, (n.get("sugar") or 0) * 4 / kcal - .15) * 60)
    s -= min(25, max(0, (n.get("satfat") or 0) * 9 / kcal - .08) * 130)
    s -= min(25, max(0, kcal - 550) / 14)
    return round(max(0, min(100, s)))


FIT_MIN = 50
