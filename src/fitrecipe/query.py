"""Entende o pedido em português (ou inglês): números, restrições, exclusões e termos com sinônimos."""
import re

from .cuisines import CUISINES
from .nutrients import BY_TAG, NUTRIENTS, patterns
from .nutrition import _ALIAS, _MAXW, norm

# Pratos e palavras que não são ingredientes. Ingredientes já vêm da tabela de alimentos.
WORDS = {
    "strogonoff": "stroganoff", "estrogonofe": "stroganoff", "lasanha": "lasagna lasagne", "risoto": "risotto", "nhoque": "gnocchi", "homus": "hummus",
    "tabule": "tabbouleh tabouli", "quibe": "kibbeh", "torrada": "toast", "mingau": "porridge oatmeal", "crepe": "crepe", "caldo verde": "caldo",
    "ovos mexidos": "scrambled", "frango xadrez": "kung pao", "bolinho": "patties cakes fritters", "chilli": "chili", "taco": "taco", "caril": "curry",
    "sopa": "soup", "salada": "salad", "bolo": "cake", "torta": "pie tart", "panqueca": "pancake crepe", "biscoito": "cookie biscuit",
    "ensopado": "stew", "guisado": "stew", "assado": "roast baked", "grelhado": "grilled", "frito": "fried", "forno": "baked oven",
    "sanduiche": "sandwich", "hamburguer": "burger", "almondega": "meatball", "espetinho": "skewer kebab", "vitamina": "smoothie shake",
    "suco": "juice", "molho": "sauce", "pasta": "pasta", "patê": "dip spread", "pate": "dip spread", "omelete": "omelette omelet",
    "refogado": "stir-fry stir", "pure": "mash puree", "barrinha": "bar", "barra": "bar",
    "sobremesa": "dessert", "doce": "dessert sweet", "lanche": "snack", "almoco": "lunch main", "jantar": "dinner main",
    "cafe da manha": "breakfast", "desjejum": "breakfast", "marmita": "meal prep bowl", "bebida": "drink beverage", "sorvete": "ice cream",
    "esfiha": "sfiha sfeeha fatayer lahmacun lahmajoun", "esfirra": "sfiha esfiha sfeeha fatayer lahmacun lahmajoun", "sfiha": "esfiha sfeeha fatayer lahmacun lahmajoun",
    "curry": "curry curries caril korma vindaloo", "pita": "pita", "churrasco": "barbecue barbecued bbq barbeque churrasco churrasqueira", "barbecue": "bbq barbecued barbeque churrasco", "bbq": "barbecue barbecued barbeque churrasco",
    "tortilha": "tortilla", "tortilla": "tortilla", "sushi": "sushi maki nigiri sashimi temaki", "embutido": "pastrami salami prosciutto bresaola terrine pate deli jerky charcuterie",
    "charcutaria": "charcuterie pastrami salami prosciutto bresaola terrine pate pâté deli jerky frankfurters", "charcuterie": "charcutaria pastrami salami prosciutto bresaola terrine pate pâté deli jerky frankfurters",
    "airfryer": "air fryer", "microondas": "microwave", "wrap": "wrap",
}
# Nomes que só valem no título: "ham" na lista de ingredientes não faz do prato uma charcutaria.
TITLE_ONLY = {"esfiha", "esfirra", "sfiha", "pita", "churrasco", "barbecue", "bbq", "tortilha", "tortilla", "sushi", "embutido", "charcutaria", "charcuterie", "curry"}
STOP = set("""a o as os um uma de da do das dos com para pra por e ou em no na nos nas que quero queria receita receitas fitness fit saudavel
saudaveis comida prato pratos algo alguma algum tipo me minha meu bem muito mais menos mas facil simples boa bom ideia ideias opcao opcoes
rico rica ricos ricas fonte alimento alimentos the of with and or for recipe recipes healthy some i want an in to ate fazer cozinhar tenho dishes dish food meal meals low high rich easy good best make me something give show find que seja""".split())
TAGS = [
    (r"(?:snacks?|lanches?) (?:protei\w+|ric[oa]s? em proteinas?|com proteina)|protein snacks?", "snack-proteico"),
    *patterns(),
    (r"(?:com |de )?(?:carboidratos? (?:de|com) )?baix[oa] (?:ig|indice glicemico)(?: e (?:de )?baixa carga glicemica)?|low[- ](?:gi|glycemic(?: index)?)(?! load)|para diabeticos?|diabetic[- ]friendly", "baixo-indice-glicemico"),
    (r"(?:com |de )?baix[oa] (?:cg|(?:carga|densidade|carga e densidade) glicemica)|low[- ](?:gl|glycemic load)", "baixa-carga-glicemica"),
    (r"alta proteina|alto teor de proteina|ric[oa]s? em proteinas?|protei(?:co|ca)s?|hiperprotei\w+|high[- ]protein", "alta-proteina"),
    (r"low[- ]?carb|pouco carboidrato|baixo carboidrato|cetogenic[oa]|keto", "low-carb"),
    (r"pre[- ]?treino|antes d[oe] treino|pre[- ]?workout", "pre-treino"),
    (r"pos[- ]?treino|depois d[oe] treino|post[- ]?workout", "pos-treino"),
    (r"(?:com )?(?:pouca|baixa|menos) gordura|(?:com )?baixo teor de gordura|sem gordura|low[- ]?fat|fat[- ]free", "pouca-gordura"),
    (r"vegan[oa]?s?", "vegana"), (r"vegetarian[oa]s?|sem carne|vegetarians?|meatless", "vegetariana"),
    (r"sem gluten|gluten[- ]free|celiac[oa]s?", "sem-gluten"),
    (r"sem lactose|sem leite|sem laticinios?|dairy[- ]free|lactose[- ]free", "sem-lactose"),
    (r"sem acucar(?: adicionado)?|sugar[- ]free|zero acucar|no added sugar", "sem-acucar"),
    (r"sem (?:carne de )?porco(?: (?:e|nem) (?:sem )?alcool)?|no pork(?: or alcohol)?|sem alcool|alcohol[- ]free|halal", "sem-porco-alcool"),
    (r"(?:com )?passo a passo|step[- ]by[- ]step", "passo-a-passo"),
    (r"rapid[oa]s?|quick|fast", "rapida"),
    (r"leves?|light|pouca caloria|poucas calorias|baixa caloria|emagrecer|low[- ]calorie", "leve"),
]
KINDS = [(r"peixes?|fish", "p-peixe"), (r"frutos do mar|mariscos?|seafood|shellfish", "p-frutos-do-mar"), (r"carne bovina|carne vermelha|red meat|beef", "p-bovina"),
         (r"leguminosas?|legumes and beans|pulses", "p-leguminosas")]
_LESS = r"(?:ate|menos de|menos que|no maximo|maximo(?: de)?|abaixo de|under|less than|<=?|em)"
_MORE = r"(?:mais de|mais que|pelo menos|no minimo|minimo(?: de)?|acima de|over|more than|at least|>=?|com)"
_UNIT = [("protein", r"(?:g|gramas?)?\s*(?:(?:de|of)\s+)?(?:proteinas?|protein)"), ("carbs", r"(?:g|gramas?)?\s*(?:(?:de|of)\s+)?(?:carboidratos?|carbos?|carbs?)"),
         ("fat", r"(?:g|gramas?)?\s*(?:(?:de|of)\s+)?(?:gorduras?|fat)"), ("fiber", r"(?:g|gramas?)?\s*(?:(?:de|of)\s+)?(?:fibras?|fiber)"),
         ("kcal", r"(?:kcal|cal|calorias?|calories)"), ("minutes", r"(?:minutos?|min|minutes)")]


# "brasileira", "do Brasil", "Brazilian" -> c-br; "nórdica" -> g-nordic
_COUNTRY = dict(x.split(":") for x in """brasil:br brazil:br mexico:mx colombia:co argentina:ar peru_pais:pe chile:cl venezuela:ve equador:ec bolivia:bo uruguai:uy
paraguai:py cuba:cu jamaica:jm haiti:ht canada:ca italia:it italy:it franca:fr france:fr espanha:es spain:es portugal:pt inglaterra:gb england:gb escocia:gb inglesa:gb
escocesa:gb irlanda:ie ireland:ie alemanha:de germany:de austria:at suica:ch switzerland:ch holanda:nl neerlandesa:nl belgica:be suecia:se sweden:se noruega:no norway:no
dinamarca:dk denmark:dk finlandia:fi finland:fi islandia:is iceland:is russia:ru ucrania:ua ukraine:ua polonia:pl poland:pl hungria:hu hungary:hu romenia:ro bulgaria:bg servia:rs
grecia:gr greece:gr turquia:tr turkey_pais:tr libano:lb lebanon:lb siria:sy palestina:ps jordania:jo iraque:iq iraq:iq ira:ir iran:ir iraniana:ir israel:il egito:eg egypt:eg
marrocos:ma morocco:ma tunisia:tn argelia:dz sudao:sd somalia:so etiopia:et ethiopia:et nigeria:ng gana:gh ghana:gh senegal:sn quenia:ke kenya:ke china:cn taiwan:tw japao:jp japan:jp
coreia:kr korea:kr mongolia:mn vietna:vn vietnam:vn tailandia:th thailand:th laos:la camboja:kh cambodia:kh malasia:my malaysia:my indonesia:id filipinas:ph philippines:ph
india:in paquistao:pk pakistan:pk bangladesh:bd nepal:np afeganistao:af afghanistan:af australia:au eua:us usa:us americana:us british:gb britanica:gb
saudita:sa arabia:sa iemen:ye iemem:ye yemen:ye iemenita:ye nicaragua:ni panama:pa belarus:by bielorrussia:by lituania:lt lithuania:lt letonia:lv latvia:lv moldavia:md moldova:md azerbaijao:az azerbaijan:az uzbequistao:uz uzbekistan:uz cazaquistao:kz kazakhstan:kz georgia:ge armenia:am noruegues:no dinamarques:dk""".split())
_REGION = {"nordica": "nordic", "nordico": "nordic", "nordicas": "nordic", "nordic": "nordic", "escandinava": "nordic", "scandinavian": "nordic", "arabe": "middleeast", "arabic": "middleeast",
           "arabes": "middleeast", "middle eastern": "middleeast", "oriente medio": "middleeast", "muculmana": "muslim", "muculmanas": "muslim", "islamica": "muslim", "muslim": "muslim", "halal": "muslim",
           "africana": "africa", "africanas": "africa", "african": "africa", "africa": "africa", "asiatica": "asia", "asian": "asia", "asia": "asia",
           "latina": "latin", "latin american": "latin", "caribenha": "latin", "caribbean": "latin", "balkan": "east"}
_REGION |= {k[:-1] + "o" + s: v for k, v in [*_REGION.items()] if k in ("muculmana", "islamica", "africana", "asiatica", "nordica", "latina", "escandinava", "caribenha") for s in ("", "s")}
_REGION |= {k + "s": v for k, v in [*_REGION.items()] if k in ("islamica", "asiatica", "latina", "escandinava", "caribenha")}
_PLACES = {**{k: f"g-{v}" for k, v in _REGION.items()}, **{k: f"c-{v}" for k, v in _COUNTRY.items() if "_" not in k}}
for _c, _x in CUISINES.items():
    _w = norm(_x["pt"])
    if " " not in _w:
        _PLACES.update({_w: f"c-{_c}", _w + "s": f"c-{_c}"})
        if _w.endswith("esa"):
            _PLACES.update({_w[:-1]: f"c-{_c}", _w[:-3] + "eses": f"c-{_c}"})
        elif _w.endswith("a"):
            _PLACES.update({_w[:-1] + "o": f"c-{_c}", _w[:-1] + "os": f"c-{_c}"})
    _PLACES[norm(_x["en"])] = f"c-{_c}"
_PLACES = {k: v for k, v in _PLACES.items() if k not in ("indio", "peru", "suico", "turco", "turca")} | {"turca": "c-tr", "turco": "c-tr", "suico": "c-ch", "coreano": "c-kr"}
_PLACE_RX = re.compile(r"\b(?:(?:comida|cozinha|culinaria|receitas?|pratos?|cuisine|food|dish(?:es)?|estilo)\s+)?(?:d[aoe]s? |from )?(" +
                       "|".join(sorted(map(re.escape, _PLACES), key=len, reverse=True)) + r")\b(?! (?:yogurt|toast|fries|muffins?|cheese|sausage|bread|sprouts?|nuts?))(?:\s+(?:cuisine|food|style))?")


def _sing(w):
    for a, b in (("oes", "ao"), ("ns", "m"), ("eis", "el"), ("res", "r"), ("zes", "z"), ("s", "")):
        if w.endswith(a) and len(w) > len(a) + 2:
            return w[: -len(a)] + b
    return w


def _group(phrase):
    """Sinônimos de uma palavra ou expressão, incluindo o par PT/EN."""
    for p in (phrase, _sing(phrase)):
        if p in _ALIAS and p not in TITLE_ONLY:
            f = _ALIAS[p]
            # Só o nome principal do alimento: nem todo "peixe" é sinônimo de "tilápia".
            return [phrase, f["name"]] if p in (norm(f["name"]), *_main_pt(f)) else [phrase]
        if p in WORDS:
            return [phrase, *([WORDS[p]] if " " in WORDS[p] and p in ("airfryer", "sorvete") else WORDS[p].split())]
    return None


def _main_pt(f):
    return [norm(a) for a in f["aliases"] if a not in f["name"]]


def understand(q):
    t = " " + re.sub(r"[?!.;:]+(?=\s|$)", " ", norm(q or "")) + " "
    out = {"limits": [], "tags": [], "terms": [], "exclude": [], "cuisines": [], "proteins": []}
    for col, unit in _UNIT:
        m, op = re.search(rf"\b(?:{_LESS})\s*(\d+)\s*{unit}\b", t), "<="
        if not m:
            m, op = re.search(rf"\b(?:{_MORE})\s*(\d+)\s*{unit}\b", t), ">="
        if not m:
            m, op = re.search(rf"\b(\d+)\s*{unit}\b", t), ">=" if col in ("protein", "fiber") else "<="
        if m:
            v = int(m[1])
            out["limits"].append((col, op, v))
            t = t[: m.start()] + " " + t[m.end():]
    for rx, tag in TAGS:
        t, n = re.subn(rf"\b(?:{rx})\b", " ¤ " if tag in BY_TAG else " ", t)
        if n and tag not in out["tags"]:
            out["tags"].append(tag)
    again = "¤" in t
    while again:  # "rica em vitamina A, ferro e zinco": os seguintes vêm sem o "rica em"
        again = False
        for x in NUTRIENTS.values():
            t, n = re.subn(rf"¤\s*(?:,|e|and|\+)\s*(?:{x['rx']})(?![a-z0-9])", "¤ ", t)
            if n:
                again = True
                out["tags"] = list(dict.fromkeys([*out["tags"], x["tag"]]))
    t = t.replace("¤", " ")
    t = re.sub(r"\b(?:pao|paes|massa de pao) (?:sirio|arabe|pita)s?\b|\bpaes sirios\b|\bpita breads?\b", " pita ", t)
    # "castanha do brasil" e "batata inglesa" são ingredientes, não cozinhas.
    for m in list(_PLACE_RX.finditer(re.sub(r"(?:castanha|noz) do brasil|batatas? inglesas?|brazil nuts?|repolho chines|chinese cabbage|couve de bruxelas", lambda m: "_" * len(m[0]), t)))[::-1]:
        out["cuisines"].insert(0, _PLACES[m[1]])
        t = t[:m.start()] + " " + t[m.end():]
    out["cuisines"] = list(dict.fromkeys(out["cuisines"]))
    for rx, kind in KINDS:  # "peixe" é qualquer peixe, e não um peixe só
        t, n = re.subn(rf"(?<!sem )(?<!without )(?<!no )\b(?:{rx})\b(?! (?:sauce|stock|oil))", " ", t)
        if n:
            out["proteins"].append(kind)
    words = re.findall(r"[a-z0-9][a-z0-9'\-]*", t)
    i, neg = 0, False
    while i < len(words):
        w = words[i]
        if w in ("sem", "without", "no") and (w != "no"):
            neg, i = True, i + 1
            continue
        for n in range(min(max(_MAXW, 3), len(words) - i), 0, -1):
            phrase = " ".join(words[i:i + n])
            if n == 1 and phrase in STOP:
                g = None
                break
            g = _group(phrase)
            if g:
                break
        else:
            n, g = 1, [w]
            s = _sing(w)
            if s != w:
                g.append(s)
        if g:
            g = list(dict.fromkeys(g))
            out["exclude" if neg else "terms"].append(g)
        if not (neg and g is None):
            neg = neg and words[i + n:i + n + 1] == ["e"]
        i += n
    return out
