"""Textos curtos nos dois idiomas: etiquetas, tipos de proteína, categorias e avisos."""
from .nutrients import NUTRIENTS

TAGS = {
    "alta-proteina": ("Alta proteína", "High protein"), "low-carb": ("Low carb", "Low carb"), "leve": ("Até 400 kcal", "Up to 400 kcal"),
    "pouca-gordura": ("Pouca gordura", "Low fat"), "pre-treino": ("Pré-treino", "Pre-workout"), "pos-treino": ("Pós-treino", "Post-workout"),
    "vegana": ("Vegana", "Vegan"), "vegetariana": ("Vegetariana", "Vegetarian"), "sem-gluten": ("Sem glúten", "Gluten free"),
    "sem-lactose": ("Sem lactose", "Dairy free"), "sem-acucar": ("Sem açúcar adicionado", "No added sugar"), "rapida": ("Até 30 min", "Up to 30 min"),
    "sem-porco-alcool": ("Sem porco nem álcool", "No pork or alcohol"),
    "snack-proteico": ("Snack proteico", "Protein snack"), "baixo-indice-glicemico": ("Baixo índice glicêmico", "Low glycemic index"),
    "baixa-carga-glicemica": ("Baixa carga glicêmica", "Low glycemic load"),
    "passo-a-passo": ("Com passo a passo", "With full steps"),
    # "Rica em" para cada vitamina, mineral e fibra, com 30% ou mais do valor diário por porção.
    **{x["tag"]: ("Rica em " + (x["pt"][0].lower() + x["pt"][1:]), "High in " + (x["en"][0].lower() + x["en"][1:])) for x in NUTRIENTS.values()},
}
PROTEINS = {
    "p-frango": ("Frango", "Chicken"), "p-peru": ("Peru", "Turkey"), "p-bovina": ("Carne bovina", "Beef"), "p-suina": ("Carne suína", "Pork"),
    "p-cordeiro": ("Cordeiro", "Lamb"), "p-peixe": ("Peixe", "Fish"), "p-frutos-do-mar": ("Frutos do mar", "Seafood"), "p-ovos": ("Ovos", "Eggs"),
    "p-laticinios": ("Laticínios", "Dairy"), "p-whey": ("Whey", "Whey"), "p-leguminosas": ("Feijões e leguminosas", "Beans and legumes"),
    "p-soja": ("Tofu e soja", "Tofu and soy"), "p-castanhas": ("Castanhas e sementes", "Nuts and seeds"),
}
CATEGORIES = {
    "main": ("Prato principal", "Main dish"), "soup": ("Sopa", "Soup"), "salad": ("Salada", "Salad"), "breakfast": ("Café da manhã", "Breakfast"),
    "snack": ("Lanche", "Snack"), "side": ("Acompanhamento", "Side dish"), "dessert": ("Sobremesa", "Dessert"), "drink": ("Bebida", "Drink"),
    "bread": ("Pão", "Bread"), "sauce": ("Molho ou pastinha", "Sauce or dip"),
}
LIMITS = {  # coluna: nome, unidade
    "protein": ("Proteína", "Protein", "g"), "kcal": ("Calorias", "Calories", "kcal"), "carbs": ("Carboidrato", "Carbs", "g"),
    "fat": ("Gordura", "Fat", "g"), "minutes": ("Tempo", "Time", "min"), "fiber": ("Fibra", "Fiber", "g"),
}
LANGS = ("pt", "en")


def pick(pair, lang):
    return pair[1 if lang == "en" else 0]


def limit(col, op, value, lang):
    name, unit = pick(LIMITS[col], lang), LIMITS[col][2]
    word = {"pt": {"<=": "até", ">=": "a partir de"}, "en": {"<=": "up to", ">=": "at least"}}[lang if lang == "en" else "pt"][op]
    return f"{name} {word} {value:g} {unit}"


def label(tag, lang):
    """Nome de uma etiqueta, tipo de proteína, cozinha (c-xx), região (g-xx) ou categoria (k-xx)."""
    from .cuisines import CUISINES, REGIONS
    if tag.startswith("c-"):
        return CUISINES[tag[2:]]["en" if lang == "en" else "pt"]
    if tag.startswith("g-"):
        return pick(REGIONS[tag[2:]], lang)
    if tag.startswith("k-"):
        return pick(CATEGORIES[tag[2:]], lang)
    return pick(TAGS.get(tag) or PROTEINS[tag], lang)
