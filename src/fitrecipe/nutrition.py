"""Lê ingredientes em texto livre (PT/EN), estima gramas e calcula nutrição pela tabela USDA."""
import json, re, unicodedata
from functools import lru_cache
from pathlib import Path

from .nutrients import MICRO

NUTRIENTS = ("kcal", "protein", "carbs", "fat", "fiber", "sugar", "satfat", "sodium", *MICRO)
FOODS = json.loads((Path(__file__).parent / "foods.json").read_text(encoding="utf-8"))
BY_NAME = {f["name"]: f for f in FOODS}
# Temperos, pós e itens usados às pitadas: muito ricos por 100 g, mas ninguém come 100 g deles.
_PINCH = {"nuts", "cooking spray", "maple syrup", "evaporated milk", "condensed milk", "flour", "lard", "buttermilk", "spice", "oregano", "parsley", "black pepper", "cinnamon", "yeast", "cocoa", "baking powder", "salt", "vanilla", "chili", "milk powder", "seaweed", "tomato paste", "gelatin", "mustard", "lemon zest", "garlic", "ginger", "molasses",
          "bread crumbs", "mayonnaise", "margarine", "oil", "whey", "capers", "fish sauce", "coffee", "chocolate", "soy sauce", "worcestershire sauce", "egg yolk", "textured vegetable protein", "sweetener", "cooked rice", "hot sauce", "coconut flour", "coconut", "butter", "rice"}


def richest(nutrient, n=6):
    """Alimentos com mais deste nutriente por 100 g: [(nome PT, nome EN)]."""
    top = sorted((f for f in FOODS if f["name"] not in _PINCH and f[nutrient] > 0), key=lambda f: -f[nutrient])
    return [(f["pt"], f["name"]) for f in top[:n]]


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("⁄", "/"))
    return "".join(c for c in s if not unicodedata.combining(c))


_ALIAS = {}
for _f in FOODS:
    for _a in _f["aliases"]:
        _ALIAS.setdefault(norm(_a), _f)
_MAXW = max(len(a.split()) for a in _ALIAS)

ML = {"cup": 240, "cups": 240, "c": 240, "xicara": 240, "xicaras": 240, "tablespoon": 15, "tablespoons": 15, "tbsp": 15,
      "tbsps": 15, "tbs": 15, "tb": 15, "teaspoon": 5, "teaspoons": 5, "tsp": 5, "tsps": 5, "ml": 1, "milliliter": 1,
      "milliliters": 1, "millilitre": 1, "millilitres": 1, "l": 1000, "liter": 1000, "liters": 1000, "litre": 1000,
      "litres": 1000, "litro": 1000, "litros": 1000, "pint": 473, "pints": 473, "pt": 473, "quart": 946, "quarts": 946,
      "qt": 946, "gallon": 3785, "gallons": 3785, "dash": 0.6, "dashes": 0.6, "pinch": 0.3, "pinches": 0.3, "pitada": 0.3, "pitadas": 0.3,
      "copo": 200, "copos": 200, "cl": 10, "dl": 100,
      "glass": 200, "glasses": 200, "ladle": 100, "ladles": 100, "spoon": 15, "spoons": 15, "spoonful": 15, "spoonfuls": 15, "splash": 10, "drizzle": 10}
G = {"hg": 100, "dag": 10, "g": 1, "gr": 1, "gram": 1, "grams": 1, "gramme": 1, "grammes": 1, "grama": 1, "gramas": 1, "kg": 1000, "kilogram": 1000,
     "kilograms": 1000, "kilo": 1000, "quilo": 1000, "quilos": 1000, "oz": 28.35, "ounce": 28.35, "ounces": 28.35,
     "lb": 453.6, "lbs": 453.6, "pound": 453.6, "pounds": 453.6}
CAN = {"can", "cans", "tin", "tins", "lata", "latas", "jar", "jars", "package", "packages", "pkg", "packet", "pacote", "box", "bag"}
BUNCH = {"bunch": 60, "bunches": 60, "maco": 60, "macos": 60, "handful": 20, "handfuls": 20, "punhado": 20, "sprig": 2, "sprigs": 2,
         "ramo": 2, "ramos": 2, "stick": None, "slice": None, "slices": None, "fatia": None, "fatias": None}
SLICE = {"bread": 28, "whole wheat bread": 32, "bacon": 28, "ham": 28, "cheese": 21, "mozzarella": 21, "lemon": 8, "orange": 15,
         "onion": 14, "tomato": 20, "ginger": 3, "cucumber": 7, "apple": 20, "pineapple": 80, "turkey": 28, "paneer": 30}
FRAC = {"½": .5, "⅓": 1/3, "⅔": 2/3, "¼": .25, "¾": .75, "⅛": .125, "⅜": .375, "⅝": .625, "⅞": .875, "⅕": .2, "⅙": 1/6}
PRE_COOKED = 0.4  # peso cru aproximado de arroz, massa e grãos medidos já cozidos
_NUM = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:[.,]\d+)?)"
# Palavras que mudam o alimento por completo: melhor não reconhecer do que errar.
_VETO = re.compile(r"\b(?:peanut|coconut|almond|oat|rice|soy|cashew|vegan|dairy-free|plant-based)\s+(?:milk|cream|yogurt|cheese)\b")


# "azeite", sem quantidade: o que costuma ir numa receita inteira. Só para itens de tempero, nunca para o ingrediente principal.
_SOME = {**dict.fromkeys(("olive oil", "oil", "butter", "margarine", "lemon juice", "vinegar", "soy sauce", "fish sauce", "parmesan", "honey"), 14.0),
         **dict.fromkeys(("garlic", "ginger", "chili", "mustard", "hot sauce", "worcestershire sauce", "capers", "sesame oil", "vanilla", "ketchup"), 6.0),
         "lemon zest": 2.0, "lemon": 50.0, "green onion": 15.0, "lettuce": 30.0, "wine": 60.0}


def _to_float(s):
    s = s.strip().replace(",", ".")
    total = 0.0
    for part in s.split():
        if "/" in part:
            a, b = part.split("/")
            total += float(a) / float(b) if float(b) else 0
        else:
            total += float(part)
    return total


def _amount(text):
    """(quantidade, resto) — faixas viram média; '1 1/2' e '½' são aceitos."""
    m = re.match(rf"\s*(?:about |approx\.? |cerca de )?({_NUM})(?:\s*(?:-|–|to|or|a|ou)\s*({_NUM}))?\s*", text)
    if not m:
        m2 = re.match(r"\s*(a|an|one|um|uma|half|meia|meio)\s+", text)
        if m2:
            return (.5 if m2[1] in ("half", "meia", "meio") else 1.0), text[m2.end():]
        return None, text
    a = _to_float(m[1])
    if m[2]:
        a = (a + _to_float(m[2])) / 2
    return a, text[m.end():]


# Produtos prontos: "cream of mushroom soup" não é cogumelo. Sem nome próprio na tabela, ficam sem reconhecer.
_PROCESSED = re.compile(r"\b(soups?|mix|mixes|dressings?|ravioli|tortellini|gnocchi|stuffing|gravy|puddings?|cakes?|pies?|crusts?|cereals?|granola|"
                        r"pesto|alfredo|teriyaki|enchilada|bisquick|biscuits?|rolls?|muffins?|pizza|dough|substitutes?|burgers?|patty|patties|flakes|"
                        r"cookies?|candy|candies|ice cream|sherbet|topping|dip|pierogi|imitation|ale|cola|soda|chips|flavou?red|sauce|relish|marmalade)\b")


def _lookup(phrase):
    for p in (phrase, phrase[:-1] if phrase.endswith("s") else phrase + "s", phrase[:-2] if phrase.endswith("es") else phrase + "es"):
        if p in _ALIAS:
            return _ALIAS[p]
    return None


@lru_cache(maxsize=200_000)
def matches(text):
    """Todos os alimentos citados: (tamanho do nome, posição, alimento, nome). Os nomes não se sobrepõem."""
    words, out, i = re.findall(r"[a-z'\-]+", text), [], 0
    while i < len(words):
        for n in range(min(_MAXW, len(words) - i), 0, -1):
            name = " ".join(words[i:i + n])
            f = _lookup(name)
            if f:
                out.append((n, i, f, name))
                i += n
                break
        else:
            i += 1
    return out


def match_food(text):
    """Alimento de nome mais longo no texto; empate vai para o que aparece por último."""
    found = matches(text)
    if not found:
        return None
    n, _, food, name = max(found, key=lambda x: x[:2])
    if any(w not in " ".join(x[3] for x in found) for w in (m[1] for m in _PROCESSED.finditer(text))):
        return None
    veto = _VETO.search(text)
    return None if veto and veto[0] not in _ALIAS and "d" in food["flags"] else food


@lru_cache(maxsize=200_000)
def parse(raw):
    """Devolve (alimento | None, gramas | None). gramas=0 quando é 'a gosto'."""

    t = re.sub(r"[½⅓⅔¼¾⅛⅜⅝⅞⅕⅙]", lambda m: " %.3f" % FRAC[m[0]], raw.lower())
    t = norm(re.sub(r"(\d)\s+0\.(\d+)", lambda m: "%.3f" % (int(m[1]) + float("0." + m[2])), t))
    par = " ".join(re.findall(r"\(([^)]*)\)", t))
    body = re.sub(r"\([^)]*\)", " ", t)
    body = re.sub(r"(\d)([a-z])", r"\1 \2", body)
    qty, rest = _amount(body)
    head = re.split(r",| - | for | para | or | ou ", rest)[0]
    food = match_food(head) or match_food(rest) or match_food(par)
    if food is None:
        return None, None
    if qty is None:
        spice = re.search(r"to taste|a gosto|garnish|optional|opcional|pinch|dash|as needed|for serving|sprinkl", t)
        light = food["name"] in ("salt", "black pepper", "spice", "oregano", "cinnamon", "parsley", "water", "cooking spray")
        return food, 0.0 if spice or light else _SOME.get(food["name"])
    rest = re.sub(r"^(?:heaping|heaped|level|scant|large|small|medium|good|fl\.?|fluid)\s+", "", rest.strip())
    unit_m = re.match(r"([a-z]+)\.?\b", rest)
    unit = unit_m[1] if unit_m else ""
    if unit in ("colher", "colheres"):
        ml = 5 if re.search(r"colher(?:es)? (?:\([^)]*\) )?(?:de )?cha", rest) else 15
        return food, qty * ml * _density(food)
    cooked = PRE_COOKED if re.search(r"\b(cooked|cozid[oa]s?)\b", body) and food["name"] in (
        "rice", "brown rice", "pasta", "quinoa", "lentil", "couscous", "barley", "whole wheat pasta") else 1
    if unit in G:
        return food, qty * G[unit] * cooked
    if unit in ML:
        return food, qty * ML[unit] * _density(food) * cooked
    inner = re.search(rf"({_NUM})\s*-?\s*(g|gr|grams?|gramas?|kg|oz|ounces?|lbs?|pounds?|ml)\b", par + " ; " + rest)
    if inner and (unit in CAN or inner[0] in rest or not food["each"]):
        g = _to_float(inner[1]) * G.get(inner[2], 1)
        return food, qty * g
    if unit in CAN:
        return food, qty * (food["each"] if food["each"] >= 100 else 400)
    if unit in BUNCH:
        g = BUNCH[unit]
        if unit == "stick":
            g = 113 if food["name"] in ("butter", "margarine") else food["each"]
        elif g is None:
            g = SLICE.get(food["name"], 20)
        return food, qty * g
    if food["each"]:
        size = 1.25 if re.search(r"\b(large|grande)", rest[:20] + body[:20]) and food["name"] != "egg" else 1
        return food, qty * food["each"] * size
    return food, None


_DRY = {"spice", "oregano", "cinnamon", "black pepper", "mustard"}


def _density(food):
    return (food["cup"] or 240) / 240


def analyse(ingredients, servings, grams=None):
    """Nutrição por porção, cobertura e alimentos reconhecidos.

    `coverage` é a fração de ingredientes com alimento e peso conhecidos. A nutrição só sai quando ela
    chega a 80% e há porções: abaixo disso o número enganaria mais do que ajudaria."""
    total = dict.fromkeys(NUTRIENTS, 0.0)
    foods, weighed, lines, by_food = [], 0, 0, {}
    recognised, flags = 0, set()
    starch = rated = heat = 0.0  # carboidrato disponível, a parte dele com índice glicêmico conhecido, e a soma ponderada
    for i, raw in enumerate(ingredients):
        if not raw.strip() or raw.rstrip().endswith(":"):
            continue
        lines += 1
        food, weight = parse(raw)
        if grams:  # a fonte já trouxe (ou o importador já estimou) o peso
            weight = grams[i]
        for _, _, f, _ in matches(norm(raw)):
            flags |= set(f["flags"])
        if food:
            recognised += 1
            if food["name"] not in foods:
                foods.append(food["name"])
        if food and weight is not None:
            weighed += 1
            # Base que lista "páprica" sem a medida faz o peso sair alto: tempero seco conta no máximo 3 g por porção nas vitaminas e minerais.
            dry = min(weight, 3 * servings) if servings and food["name"] in _DRY else weight
            for k in NUTRIENTS:
                total[k] += food[k] * (dry if k in MICRO else weight) / 100
            net = max(0.0, food["carbs"] - food["fiber"]) * weight / 100
            starch += net
            if food["gi"]:
                rated, heat = rated + net, heat + net * food["gi"]
            by_food[food["name"]] = by_food.get(food["name"], 0) + food["protein"] * weight / 100
    cov = weighed / lines if lines else 0
    per = None
    if servings and cov >= .8 and lines >= 2:
        per = {k: round(v / servings, 1 if k in NUTRIENTS[:8] else 3) for k, v in total.items()}
        if not 20 <= per["kcal"] <= 1600:
            per = None  # porções ou quantidades implausíveis
    return {"per_serving": per, "coverage": round(cov, 2), "foods": foods, "flags": "".join(sorted(flags)), "protein_by_food": by_food,
            # Índice glicêmico da refeição: média dos alimentos, pesada pelo carboidrato disponível de cada um. Só com 80% dele conhecido.
            "gi": round(heat / rated) if cov >= .8 and starch and rated / starch >= .8 else None,
            "all_recognised": lines > 0 and recognised == lines}
