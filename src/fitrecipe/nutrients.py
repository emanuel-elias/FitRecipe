"""Vitaminas, minerais e outros nutrientes: nome, unidade, valor diário e a etiqueta "Rica em".

Valores diários: Anvisa, Instrução Normativa 75/2020, anexo II. Uma porção é "rica em" com 30% ou mais do valor diário."""
RICH_SHARE = .30

# id, coluna do USDA SR28 (abreviado), valor diário, unidade, grupo, etiqueta, nome PT, nome EN, como as pessoas escrevem (regex, sem acento)
_TABLE = """
vita|33|800|µg|vitamins|rica-em-vitamina-a|Vitamina A|Vitamin A|(?:vitamina?|vit\\.?) a(?=[ ,]|$)|betacaroteno|retinol|beta[- ]?carotene
vitc|20|100|mg|vitamins|rica-em-vitamina-c|Vitamina C|Vitamin C|(?:vitamina?|vit\\.?) c
vitd|41|15|µg|vitamins|rica-em-vitamina-d|Vitamina D|Vitamin D|(?:vitamina?|vit\\.?) d3?
vite|40|15|mg|vitamins|rica-em-vitamina-e|Vitamina E|Vitamin E|(?:vitamina?|vit\\.?) e(?= ?$|,| (?:com|ate|de|with|under)\\b)
vitk|43|120|µg|vitamins|rica-em-vitamina-k|Vitamina K|Vitamin K|(?:vitamina?|vit\\.?) k[12]?
b1|21|1.2|mg|vitamins|rica-em-b1|Vitamina B1 (tiamina)|Vitamin B1 (thiamin)|(?:(?:vitamina?|vit\\.?) )?b ?-?1|tiamina|thiamine?
b2|22|1.2|mg|vitamins|rica-em-b2|Vitamina B2 (riboflavina)|Vitamin B2 (riboflavin)|(?:(?:vitamina?|vit\\.?) )?b ?-?2|riboflavina?
b3|23|15|mg|vitamins|rica-em-b3|Vitamina B3 (niacina)|Vitamin B3 (niacin)|(?:(?:vitamina?|vit\\.?) )?b ?-?3|niacina?
b5|24|5|mg|vitamins|rica-em-b5|Vitamina B5|Vitamin B5|(?:(?:vitamina?|vit\\.?) )?b ?-?5|acido pantotenico|pantothenic acid
b6|25|1.3|mg|vitamins|rica-em-b6|Vitamina B6|Vitamin B6|(?:(?:vitamina?|vit\\.?) )?b ?-?6|piridoxina|pyridoxine
folate|29|400|µg|vitamins|rica-em-folato|Folato (B9)|Folate (B9)|(?:(?:vitamina?|vit\\.?) )?b ?-?9|folatos?|acido folico|folate|folic acid
b12|31|2.4|µg|vitamins|rica-em-b12|Vitamina B12|Vitamin B12|(?:(?:vitamina?|vit\\.?) ?)?b ?-?12|cobalamina?
choline|30|550|mg|vitamins|rica-em-colina|Colina|Choline|colina|choline
calcium|10|1000|mg|minerals|rica-em-calcio|Cálcio|Calcium|calcio|calcium
iron|11|14|mg|minerals|rica-em-ferro|Ferro|Iron|ferro|(?<!cast )iron
magnesium|12|420|mg|minerals|rica-em-magnesio|Magnésio|Magnesium|magnesio|magnesium
phosphorus|13|700|mg|minerals|rica-em-fosforo|Fósforo|Phosphorus|fosforo|phosphorus
potassium|14|3500|mg|minerals|rica-em-potassio|Potássio|Potassium|potassio|potassium
zinc|16|11|mg|minerals|rica-em-zinco|Zinco|Zinc|zinco|zinc
copper|17|0.9|mg|minerals|rica-em-cobre|Cobre|Copper|cobre|copper
manganese|18|3|mg|minerals|rica-em-manganes|Manganês|Manganese|manganes|manganese
selenium|19|60|µg|minerals|rica-em-selenio|Selênio|Selenium|selenio|selenium
fiber|8|25|g|other|rica-em-fibras|Fibras|Fiber|fibras?|fib(?:er|re)s?
"""
NUTRIENTS, GROUPS = {}, {"vitamins": ("Vitaminas", "Vitamins"), "minerals": ("Minerais", "Minerals"), "other": ("Outros nutrientes", "Other nutrients")}
for _line in _TABLE.strip().splitlines():
    _id, _col, _dv, _unit, _group, _tag, _pt, _en, _rx = _line.split("|", 8)
    NUTRIENTS[_id] = {"column": int(_col), "daily": float(_dv), "unit": _unit, "group": _group, "tag": _tag, "pt": _pt, "en": _en, "rx": _rx}
IDS = tuple(NUTRIENTS)
MICRO = tuple(k for k in IDS if k != "fiber")  # a fibra já é um campo próprio da receita
BY_TAG = {x["tag"]: k for k, x in NUTRIENTS.items()}
# A palavra sozinha só basta quando não tem outro sentido na cozinha: "panela de ferro" não é pedido de ferro.
_ALONE = {"vita", "vitc", "vitd", "vite", "vitk", "b12", "calcium", "magnesium", "potassium", "zinc", "selenium", "folate", "choline", "phosphorus", "manganese"}
_ASK = (r"(?:alimentos? |comidas? |foods? )?(?:(?:muito |bem )?(?:ric[oa]s?|altos?|altas?) em |(?:boas? )?fontes? de |com (?:muit[oa]|bastante|mais|alto teor de) |cheias? de |"
        r"(?:high|rich) (?:in|on) |(?:good )?sources? of |(?:with )?(?:lots of|plenty of|more) |high[- ])")


def patterns():
    """(regex, etiqueta) para o texto da busca; nomes mais longos primeiro, para B12 não virar B1."""
    out = []
    for k, x in sorted(NUTRIENTS.items(), key=lambda p: p[0] not in ("b12",)):
        ask = f"(?:{_ASK}|com |with )?" if k in _ALONE else _ASK
        out.append((rf"{ask}(?:{x['rx']})(?![0-9])", x["tag"]))
    return out


def share(values):
    """Parte do valor diário (0,30 = 30%) de cada nutriente de uma porção; None quando é desconhecido."""
    return {k: None if values.get(k) is None else values[k] / x["daily"] for k, x in NUTRIENTS.items()}


def rich_tags(values, margin=1):
    return [NUTRIENTS[k]["tag"] for k, v in share(values).items() if v is not None and v >= RICH_SHARE * (1 if k == "fiber" else margin)]
