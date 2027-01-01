"""Receitas em espanhol e em russo: nome, porções, nutrição, ingredientes (sem medidas) e link, já em inglês.

Uso: python scripts/import_global.py --recetas recetasdelaabuela.csv --povarenok parte1.parquet parte2.parquet

- RecetasDeLaAbuela: https://huggingface.co/datasets/somosnlp/RecetasDeLaAbuela (Open RAIL, de quem reuniu os dados): Espanha, México, Peru,
  Argentina, Chile, Colômbia, Venezuela e outros. A nutrição é estimada pelas medidas.
- Povarenok.ru: https://huggingface.co/datasets/d0rj/povarenok_recipes_detail (Apache-2.0, de quem reuniu os dados), com a nutrição por porção do site.

O preparo e as fotos são dos autores: não são copiados, a pessoa segue o link."""
import argparse, ast, collections, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from fitrecipe import cuisines  # noqa: E402
from import_web import record  # noqa: E402
from translate import translator  # noqa: E402

OUT, TOP_RUSSIAN = ROOT / "data/normalized/global.jsonl", 26000
COUNTRY = {"ESP": "es", "MEX": "mx", "PER": "pe", "ARG": "ar", "CHL": "cl", "COL": "co", "VEN": "ve", "PRI": "pr", "CUB": "cu", "ECU": "ec", "SLV": "sv", "DOM": "do", "GTM": "gt", "URY": "uy", "BOL": "bo",
           "NIC": "ni", "CRI": "cr", "PAN": "pa", "HND": "hn", "PRY": "py"}
# A coluna de país diz de onde é o texto; a categoria da página diz de onde é o prato e vem primeiro.
ORIGIN = [(re.compile(rx, re.I), c) for rx, c in (
    ("japones", "jp"), ("chin[ao]s", "cn"), ("coreana", "kr"), ("tailandes", "th"), ("vietnam", "vn"), (r"\bindi[ao]s?\b|hind", "in"), ("italian", "it"), ("frances", "fr"), ("grieg", "gr"), ("turc", "tr"), ("marroqu", "ma"),
    ("aleman", "de"), ("ingles|britán", "gb"), ("american[ao]s|estados unidos|tex-?mex", "us"), ("rus[ao]s", "ru"), ("libanes", "lb"), ("portugues", "pt"), ("brasile", "br"), ("húngar", "hu"), ("suiz", "ch"), ("suec", "se"),
    ("mexican", "mx"), ("peruan", "pe"), ("argentin", "ar"), ("chilen", "cl"), ("colombian", "co"), ("venezolan", "ve"), ("ecuatorian", "ec"), ("bolivian", "bo"), ("uruguay", "uy"), ("paraguay", "py"), ("cuban", "cu"),
    ("puertorri", "pr"), ("dominican", "do"), ("salvadoreñ", "sv"), ("guatemaltec", "gt"), ("hondureñ", "hn"), ("nicarag", "ni"), ("costarric", "cr"), ("panameñ", "pa"),
    ("español|andaluz|catalan|galleg|vasc|valencian|asturian|madrileñ|canari|aragones|extremeñ|murcian|mallorqu|castell|manch", "es"))]
RU_TITLE = [(re.compile(rf"(?i)(?<!\w)(?:{rx})(?!\w)"), x) for rx, x in (
    ("сырники?|сырников", "syrniki"), ("щи", "shchi soup"), ("на пару", "steamed"), ("щавелевый", "sorrel"), ("клецками|клёцками|клецки", "dumplings"), ("творожники", "cottage cheese fritters"), ("толстолобик", "silver carp"), ("сочники", "sochniki"), ("лукошко", "basket"),
    ("вареники", "varenyky"), ("окрошка", "okroshka"), ("солянка", "solyanka soup"), ("уха", "ukha fish soup"), ("рассольник", "rassolnik soup"), ("пельмени", "pelmeni"), ("винегрет", "vinegret beet salad"), ("холодец|студень", "meat aspic"), ("голубцы", "stuffed cabbage rolls"), ("котлетк?и", "cutlets"), ("тефтели|биточки", "meatballs"),
    ("оладьи|оладушки", "fritters"), ("бефстроганов", "beef stroganoff"), ("жаркое", "braised stew"), ("плов", "plov"), ("творожн(?:ая|ый|ое|ые)", "cottage cheese"), ("куриное филе|филе куриное", "chicken breast"), ("хек", "hake"), ("минтай", "pollock"), ("хачапури", "khachapuri"), ("лобио", "lobio"), ("харчо", "kharcho"),
    ("чахохбили", "chakhokhbili"), ("хинкали", "khinkali"), ("шурпа", "shurpa"), ("лагман", "lagman"), ("борщ", "borscht"), ("драники", "draniki"), ("салатик", "салат"), ("курочка", "курица"), ("супчик", "суп"),
    ("по[- ]восточному", "eastern style"), ("по[- ]грузински", "Georgian style"), ("по[- ]корейски", "Korean style"), ("по[- ]китайски", "Chinese style"), ("по[- ]французски", "French style"), ("по[- ]итальянски", "Italian style"),
    ("по[- ]гречески", "Greek style"), ("по[- ]турецки", "Turkish style"), ("по[- ]домашнему", "homestyle"), ("по[- ]деревенски", "country style"), ("по[- ]карибски", "Caribbean style"), ("по[- ]шанхайски", "Shanghai style"), ("по[- ]мексикански", "Mexican style"),
    ("по[- ]тайски", "Thai style"), ("по[- ]испански", "Spanish style"), ("по[- ]индийски", "Indian style"), ("по[- ]японски", "Japanese style"), ("по[- ]азиатски", "Asian style"), ("по[- ]мароккански", "Moroccan style"), ("по[- ]еврейски", "Jewish style"),
    ("по[- ]польски", "Polish style"), ("по[- ]узбекски", "Uzbek style"), ("по[- ]вьетнамски", "Vietnamese style"), ("по[- ]американски", "American style"), ("по[- ]арабски", "Arabic style"), ("по[- ]армянски", "Armenian style"), ("по[- ]русски", "Russian style"),
    ("по[- ]дюкану?|дюкан", "Dukan style"), ("в тесте", "in dough"), ("в слоеном тесте", "in puff pastry"), ("в банке", "in a jar"), ("в рукаве", "in a baking bag"), ("в пергаменте", "in parchment"), ("в фольге", "in foil"), ("в аэрогриле|аэрогриль", "in the air fryer"),
    ("в мультиварке|в мультиварке-скороварке|мультиварка", "in a slow cooker"), ("в пароварке", "steamed"), ("на гриле|на решетке|на решётке|на мангале", "grilled"), ("на сковороде|на сковородке", "in a skillet"), ("в микроволновке|в СВЧ", "in the microwave"), ("в горшочках?|в горшочке", "baked in a clay pot"),
    ("конвертики", "parcels"), ("мешочки", "pouches"), ("закусочн(?:ые|ый|ая|ое)", "savory"), ("рулетики", "rolls"), ("рулетик|рулет", "roll"), ("диетическ(?:ая|ий|ое|ие)", "light"), ("горячего копчения", "hot smoked"), ("холодного копчения", "cold smoked"),
    ("слабосол[её]н(?:ая|ый|ое|ые)|слабой соли|малосол[её]н(?:ая|ый|ое|ые)", "lightly salted"), ("грудка", "breast"), ("отбивн(?:ая|ые)", "cutlet"), ("хлебцы|хлебец", "loaf"), ("лодочки", "boats"), ("гн[её]здышки|гн[её]зда", "nests"), ("мясной хлеб", "meatloaf"),
    ("тушеное мясо|тушёное мясо|тушеная|тушёная|тушеный|тушёный", "braised"), ("пышки|пампушки", "buns"), ("заливное", "aspic"), ("творожок", "cottage cheese"), ("к завтраку|на завтрак", "for breakfast"), ("к чаю", "for tea"), ("к ужину|на ужин", "for dinner"))]


def russian_title(text):
    for rx, x in RU_TITLE:
        text = rx.sub(x, text)
    return text


RU_DISH = [(re.compile(rf"(?<!\w)(?:{rx})", re.I), c) for rx, c in (
    (r"борщ|вареник|галушк|котлет\w* по-киевски|деруны", "ua"), (r"борщ|щи(?!\w)|солянк|окрошк|ух[аи](?!\w)|пельмен|сырник|рассольник|винегрет|холодец|студень|бефстроганов|кулебяк|блины|оладь|голубц|гречневая каша|гречк\w* с|свекольник|ботвинь|расстега|"
     r"кул[еи]ш|жаркое|оливье|сельдь под шубой|пожарски", "ru"), (r"плов|лагман|самса|манты|шурпа|дымляма|узбек", "uz"), (r"хачапури|чахохбили|хинкали|лобио|сациви|харчо|чкмерули|аджапсандал|пхали|чакапули|грузин", "ge"),
    (r"долма|хоровац|армян", "am"), (r"азербайдж|довга|пити(?!\w)", "az"), (r"бешбармак|казах|баурсак", "kz"), (r"драник|белорус|мачанк", "by"), (r"литов|цеппелин", "lt"), (r"латыш|латв", "lv"), (r"молдав|мамалыг", "md"),
    (r"татарск|эчпочмак|азу(?!\w)", "ru"), (r"гуляш|венгер|паприкаш|лечо", "hu"), (r"польск|бигос|журек", "pl"), (r"корейск|кимчи|пибимпап|хе из|куксу|пулькоги", "kr"), (r"японск|суши|роллы|рамен|терияки|якитори", "jp"), (r"китайск", "cn"),
    (r"тайск|том[- ]ям|пад[- ]тай", "th"), (r"индийск|карри|масала|тандури", "in"), (r"итальянск|лазань|ризотто|пицц|карбонара|минестроне", "it"), (r"греческ|мусака|цацики|сувлаки", "gr"), (r"турецк|лахмаджун|мерджимек", "tr"),
    (r"мексикан|буррито|фахитас|кесадиль|такос|гуакамоле", "mx"), (r"испанск|паэлья|гаспачо", "es"), (r"французск|рататуй|киш(?!\w)|буйабес", "fr"), (r"немецк|айнтопф|шницел", "de"), (r"марокк|тажин|харира", "ma"), (r"йеменск", "ye"),
    (r"израил|шакшук|хумус", "il"), (r"ливанск|табуле|фалафел", "lb"), (r"вьетнам|фо бо", "vn"), (r"финск|калакукко", "fi"), (r"болгарск|таратор|шопск", "bg"), (r"чешск", "cz"), (r"сербск|плескавиц|чевапчич", "rs"))]


def words(name):
    """data/reference/<nome>: pares 'original=inglês' separados por ponto e vírgula."""
    return dict(x.split("=") for line in (ROOT / "data/reference" / name).read_text(encoding="utf-8").splitlines() for x in line.split(";") if x)


NUMBER = r"(?:\d+\s+)?\d+\s*/\s*\d+|\d+\s*[½¼¾⅓⅔⅛]|[½¼¾⅓⅔⅛]|\d+(?:[.,]\d+)?"
ES_UNIT = [(re.compile(rf"(?:{rx})\b\.?", re.I), u) for rx, u in (
    ("kilogramos?|kilos?|kgs?|k", "kg"), ("gramos?|grs?|g", "g"), ("mililitros?|cent[ií]metros c[uú]bicos|ml|cc|c\\.c", "ml"), ("centilitros?|cl", "cl"), ("decilitros?|dl", "dl"), ("litros?|l", "l"), ("libras?", "lb"), ("onzas?", "oz"),
    (r"cucharaditas?(?: (?:de )?(?:caf[eé]|t[eé]|postre))?|cucharadas? (?:pequeñas? )?de (?:caf[eé]|t[eé]|postre)|cucharadas? pequeñas?|cdtas?|cditas?", "tsp"), (r"cucharadas?(?: soperas?)?(?: de sopa)?|cdas?", "tbsp"), ("tazas?", "cup"), ("vas(?:os?|itos?)(?: (?:pequeños?|grandes?))?|copas?(?: pequeñas?)?", "glass"), ("pizcas?|pellizcos?", "pinch"), ("chorros?|chorritos?", "splash"),
    ("puñados?", "handful"), ("manojos?|ramilletes?|atados?", "bunch"), ("ramas?|ramitas?|hojas?", "sprig"), ("dientes?", "cloves"), ("lonchas?|rebanadas?|rodajas?|lonjas?|tajadas?", "slices"), ("latas?|botes?", "can"),
    ("unidad(?:es)?|piezas?|trozos?|filetes?", ""))]
ES_SIZE = re.compile(r"\s+(?:median[ao]s?|grandes?|pequeñ[ao]s?|chic[ao]s?|frescas?|frescos?|pelad[ao]s?|picad[ao]s?|cortad[ao]s?.*|rallad[ao]s?|molid[ao]s?|al gusto|troceados?|en (?:cubos|cubitos|rodajas|trozos|juliana|tiras|dados).*|finamente.*|para .*|sin .*|tipo .*)$", re.I)


# Palavras de título que o tradutor erra ("judías verdes" -> "green Jewish"): já entram em inglês.
ES_TITLE = [(re.compile(rf"(?i)(?<!\w)(?:{rx})(?!\w)"), x) for rx, x in (
    ("jud[ií]as verdes", "green beans"), ("jud[ií]as(?: blancas)?|alubias|porotos", "beans"), ("jud[ií]as negras|frijoles negros|caraotas(?: negras)?", "black beans"), ("doradas?", "sea bream"), ("lubina|corvina", "sea bass"), ("gratinad[oa]s?", "au gratin"),
    ("a la plancha|a la parrilla", "grilled"), ("alb[oó]ndigas?", "meatballs"), ("salte[nñ]as", "salteñas"), ("batidos?|licuados?", "smoothie"), ("garbanzos?", "chickpeas"), ("lentejas?", "lentils"), ("pur[eé] de (?:papas?|patatas?)", "mashed potatoes"),
    ("rellen[oa]s?", "stuffed"), ("al horno|horneados?|horneadas?", "baked"), ("al vapor", "steamed"), ("tortilla de (?:patatas?|papas?)", "Spanish potato omelette"), ("berenjenas?", "eggplant"), ("calabac[ií]n(?:es)?|calabacitas?", "zucchini"), ("calabaza|zapallo|auyama", "pumpkin"),
    ("aguacates?|paltas?", "avocado"), ("atun|atún", "tuna"), ("bacalao", "cod"), ("merluza", "hake"), ("gambas|langostinos|camarones|camaron", "shrimp"), ("setas|champi[nñ]on(?:es)?|hongos", "mushrooms"), ("pechugas? de pollo|pechugas?", "chicken breast"), ("pavo", "turkey breast"),
    ("ternera|res", "beef"), ("lomo saltado", "lomo saltado"), ("aj[ií] de gallina", "ají de gallina"), ("arroz con pollo", "chicken and rice"), ("guiso|guisad[oa]s?|estofad[oa]s?", "stew"), ("quinoa|quinua", "quinoa"), ("avena", "oatmeal"), ("depurativ[oa]", "light"),
    ("espinacas?", "spinach"), ("puerros?", "leek"), ("acelgas?", "chard"), ("coliflor", "cauliflower"), ("repollo|col", "cabbage"), ("remolachas?|betabel", "beet"), ("empanad(?:as|illas)", "empanadas"), ("empanad[oa]s?", "breaded"), ("encebollad[oa]s?", "with onions"), ("al ajillo", "with garlic"),
    ("integral(?:es)?", "whole wheat"), ("integral de arroz|arroz integral", "brown rice"), ("caser[oa]s?", "homemade"), ("hamburguesas?", "burger"), ("conejo", "rabbit"), ("mejillones", "mussels"), ("almejas", "clams"), ("calamar(?:es)?", "squid"), ("pulpo", "octopus"), ("recetas? de|recetas?", ""), ("t?inga", "tinga"), ("cerdo", "pork"), ("besugo", "sea bream"),
    ("mero", "grouper"), ("a la riojana|a la rioja", "Rioja style"), ("a la (?:panadera)|patatas panadera", "with sliced baked potatoes"), ("en adobo|adobad[oa]s?", "marinated"), ("a la brasa", "chargrilled"), ("frit[oa]s?", "fried"), ("asad[oa]s?", "roasted"), ("ensalada", "salad"), ("sopa", "soup"),
    ("perico", "perico scrambled eggs"), ("bolo[nñ]esa", "bolognese"), ("caldo", "broth"), ("cocido", "stew"), ("secreto ib[eé]rico", "Iberian pork"), ("minero", "miner style"))]


def spanish_title(text):
    s = re.sub(r"\s+", " ", text).strip().lower()
    for rx, x in ES_TITLE:
        s = rx.sub(x, s)
    return re.sub(r"\s+", " ", s).strip().capitalize()


def spanish(line):
    """'2 cucharadas soperas de Aceite de oliva' -> ('2 tbsp', 'aceite de oliva')."""
    s = re.sub(r"\s+", " ", line).strip(" .*").lower()
    inside = re.search(r"\((?:unos |aprox\.? )?(\d+) (gramos|mililitros)\)", s)
    s = re.sub(r"\([^)]*\)?", " ", s).split(",")[0].strip()
    s = re.sub(r"^(?:al gusto|c/?n|cantidad necesaria|un poco de|un poquito de)\s+", "", s)
    s = re.sub(r"^(?:un|una)\s+", "1 ", re.sub(r"^(?:medio|media)\s+", "½ ", s))
    m = re.match(rf"({NUMBER})\s*(?:(?:-|a|o)\s*(?:{NUMBER})\s*)?", s)
    amount, rest = (re.sub(r"\s*/\s*", "/", m[1]).replace(",", "."), s[m.end():]) if m else ("", s)
    unit = None
    for rx, u in ES_UNIT:
        k = rx.match(rest)
        if k and amount:
            unit, rest = u, rest[k.end():]
            break
    rest = re.sub(r"^\s*(?:de la|del|de|d)\s+", "", rest).strip()
    for _ in range(3):
        rest = ES_SIZE.sub("", rest).strip()
    if inside:
        amount, unit = inside[1], "g" if inside[2] == "gramos" else "ml"
    return (f"{amount} {unit or ''}".strip(), rest) if amount else ("", rest)


def known(name, dictionary):
    """Nome em inglês pelo dicionário; aceita qualificador no fim ("arroz arborio cocido") se ele não for outro alimento. None se não sabe."""
    if name in dictionary:
        return dictionary[name]
    w = name.split()
    for n in range(len(w) - 1, 0, -1):
        head, tail = " ".join(w[:n]), w[n:]
        if head in dictionary:
            other = [x for i in range(len(tail)) for x in (" ".join(tail[i:]), tail[i]) if x in dictionary]
            if other or len(tail) > 4 or tail[0] == "de" and re.match(r"harina|leche|aceite|salsa|crema|caldo|zumo|jugo|masa|pasta|carne|semilla|yogur|vinagre|agua|pan\b|polvo", head):
                return None
            cooked = re.search(r"cocid|hervid", name) and re.search(r"rice|quinoa|pasta|lentils|spaghetti", dictionary[head])
            return ("cooked " if cooked else "") + dictionary[head]
    return None


def recetas(path, memory):
    dictionary, out, names = words("recetas_en.txt"), [], set()
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        n = re.match(r"\d+", r["Comensales"] or "")
        if not n or r["Tiempo"] == "Postre" or not re.match(r"https?://[^/]+/.{5,}", r["URL"] or ""):
            continue
        text = r["Ingredientes"] or ""
        raw = ast.literal_eval(text) if text.startswith("[") else re.split(r",\s*(?=[\d½¼¾⅓⅔]|[A-ZÁÉÍÓÚ])", text)
        items = [spanish(x) for x in raw if x.strip() and not x.strip().endswith(":")]
        out.append((r, int(n[0]), items))
        names |= {x for _, x in items if known(x, dictionary) is None}
    memory.fill("es", "en", [*names] + [spanish_title(r["Nombre"]) for r, _, _ in out])
    to = memory.table("es", "en")
    for r, n, items in out:
        english = [f"{a} {known(x, dictionary) or to.get(x, '')}".strip() for a, x in items]
        # Óleo para fritar sem medida: a maior parte não é comida.
        fried = any(re.search(r"(?i)para fre[ií]r", x) for x in (r["Ingredientes"],))
        title = re.sub(r"(?i)^recipe (?:for|of) |\s*recipe$", "", to.get(spanish_title(r["Nombre"]), ""))
        place = next((c for rx, c in ORIGIN if rx.search(r["Nombre"])), None) or next((c for rx, c in ORIGIN if rx.search(r["Categoria"] or "")), None)
        where = [place] if place else cuisines.find(title) or [c for c in [COUNTRY.get(r["Pais"])] if c and r["Pais"] != "ESP"]
        h, m = ([int(x) for x in r["Duracion"].split(":")[:2]] if re.match(r"\d+:\d+", r["Duracion"] or "") else (0, 0))
        votes = re.search(r"\((\d+) votos", r["Valoracion y Votos"] or "")
        if fried or not title:
            yield "fritura ou sem título"
            continue
        yield record(f"ra-{r['Id']}", title, n if n <= 12 else None, english, url=r["URL"], author=None, source={"www.recetasgratis.net": "RecetasGratis", "www.yanuq.com": "Yanuq", "www.mexicoenmicocina.com": "México en mi cocina",
                     "www.directoalpaladar.com": "Directo al Paladar", "www.vitonica.com": "Vitónica"}.get(r["URL"].split("/")[2], r["URL"].split("/")[2].removeprefix("www.")), minutes=h * 60 + m or None,
                     keywords=f"{r['Nombre']} {r['Tiempo'] or ''}".strip(), reviews=int(votes[1]) if votes else 0, cuisines=where)


RU_UNIT = {"г": "g", "гр": "g", "кг": "kg", "мл": "ml", "л": "l", "ст. л.": "tbsp", "ч. л.": "tsp", "стак.": "glass", "зуб.": "cloves", "пуч.": "bunch", "щепот.": "pinch", "веточ.": "sprig", "горст.": "handful", "ломт.": "slices", "бан.": "can", "шт": ""}


def russian(path, memory):
    import pandas
    names, out = words("povarenok_en.txt"), []
    for r in pandas.concat([pandas.read_parquet(p) for p in path]).to_dict("records"):
        per = (r["nae_value"] or {}).get("Порции") if isinstance(r["nae_value"], dict) else None
        if not per or not per.get("kcal") or not re.fullmatch(r"\d{1,2}", str(r["portions_count"] or "")):
            continue
        items = [(str(i["count"] or "").strip(), names.get(i["name"].strip().lower())) for i in r["ingredients"]]
        if None in (x for _, x in items):
            yield "ingrediente fora do dicionário"
            continue
        # «Nomes poéticos» não dizem o que é o prato: saem, e a receita fica só se sobrar um nome que diga.
        title = re.sub(r"\s+", " ", re.sub(r'"[^"]*"|«[^»]*»|“[^”]*”|\([^)]*\)', " ", r["title"])).strip(" -–,.")
        if len(title.split()) < 2 and not any(rx.search(title) for rx, _ in RU_DISH) or len(title) < 4:
            yield "nome que não diz o prato"
            continue
        english = []
        for count, name in items:
            m = re.match(rf"({NUMBER})\s*(.*)$", count.replace("\\", ""))
            unit = RU_UNIT.get(m[2].strip()) if m else None
            english.append(f"{m[1].replace(',', '.')} {unit} {name}" if unit is not None else name)
        k = float(per["kcal"])
        nutrition = {"kcal": k, "protein": float(per["protein"] or 0), "carbs": float(per["carb"] or 0), "fat": float(per["fats"] or 0)}
        out.append((r, title, english, nutrition))
    for r, title, english, nutrition in best(out):
        t = str(r["cooking_time"] or "")
        minutes = int(re.match(r"\d+", t)[0]) if re.match(r"\d+ мин", t) else None
        yield r, title, english, nutrition, minutes


def best(rows):
    """As mais proteicas e menos gordas primeiro, até o limite; pratos típicos reconhecidos entram sempre."""
    def rank(x):
        n = x[3]
        return any(rx.search(x[1]) for rx, _ in RU_DISH) * .25 + 4 * n["protein"] / n["kcal"] - .5 * 9 * n["fat"] / n["kcal"] + min(x[0]["views"] or 0, 30000) / 200000
    good = [x for x in rows if 80 <= x[3]["kcal"] <= 750 and 4 * x[3]["protein"] / x[3]["kcal"] >= .15 and 9 * x[3]["fat"] / x[3]["kcal"] <= .55]
    return sorted(good, key=rank, reverse=True)[:TOP_RUSSIAN]


def povarenok(path, memory):
    chosen = []
    for x in russian(path, memory):
        if isinstance(x, str):
            yield x
        else:
            chosen.append(x)
    memory.fill("ru", "en", [russian_title(x[1]) for x in chosen])
    to = memory.table("ru", "en")
    for r, title, english, nutrition, minutes in chosen:
        full = {**nutrition, "fiber": 0.0, "sugar": 0.0, "satfat": 0.0}
        x = record("pv-" + re.search(r"/show/(\d+)", r["page_url"])[1], to[russian_title(title)], int(r["portions_count"]) if int(r["portions_count"]) <= 12 else None, english, full, url=r["page_url"], author=None, source="Povarenok.ru", minutes=minutes,
                   keywords=title, views=int(r["views"] or 0), cuisines=[c for rx, c in RU_DISH if rx.search(title)][:2] or cuisines.find(to[russian_title(title)]))
        if isinstance(x, dict):  # o site só publica estes quatro: o resto é desconhecido, não zero
            x["nutrition"] = nutrition
        yield x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recetas")
    ap.add_argument("--povarenok", nargs="*", default=[])
    a, count, seen = ap.parse_args(), collections.Counter(), set()
    with translator([("es", "en"), ("ru", "en"), ("en", "pt")]) as memory, open(OUT, "w", encoding="utf-8") as out:
        for read, path in ((recetas, a.recetas), (povarenok, a.povarenok)):
            for r in read(path, memory) if path else ():
                if isinstance(r, str):
                    count[f"{read.__name__}: {r}"] += 1
                elif r["url"] not in seen:
                    seen.add(r["url"])
                    count[r["source"]] += 1
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps(count, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
