"""Palavras de ingrediente que o tradutor erra quando a linha é curta ("1 Ei", "2 tuorli"). São trocadas pelo inglês antes de traduzir."""
import re

_WORDS = {
    "de": """eier:eggs ei:egg eigelbe?:egg|yolks eidotter:egg|yolks eiwei(?:ß|ss)e?:egg|whites eiklar:egg|whites pfeffer:pepper petersilie:parsley zucker:sugar puderzucker:powdered|sugar vanillezucker:vanilla|sugar
vanillinzucker:vanilla|sugar mehl:flour weizenmehl:wheat|flour milch:milk butter:butter sahne:cream schlagsahne:whipping|cream quark:quark knoblauch:garlic knoblauchzehen?:garlic|cloves zehen?:cloves bund:bunch prise:pinch
prisen:pinches zwiebeln?:onions schalotten?:shallots frühlingszwiebeln?:green|onions lauch:leek porree:leek suppengrün:soup|vegetables möhren?:carrots karotten?:carrots kartoffeln?:potatoes tomaten?:tomatoes paprika:bell|pepper paprikapulver:paprika|powder
muskat(?:nuss)?:nutmeg kümmel:caraway lorbeerbl(?:att|ätter):bay|leaves nelken?:cloves zimt:cinnamon ingwer:ginger öl:oil olivenöl:olive|oil sonnenblumenöl:sunflower|oil essig:vinegar senf:mustard honig:honey reis:rice nudeln:pasta
hackfleisch:ground|meat rinderhack(?:fleisch)?:ground|beef rindfleisch:beef schweinefleisch:pork hähnchen(?:brust(?:filets?)?)?:chicken|breast hühnerbrust:chicken|breast lammfleisch:lamb speck:bacon schinken:ham lachs:salmon garnelen:shrimp
linsen:lentils kichererbsen:chickpeas bohnen:beans erbsen:peas brühe:broth gemüsebrühe:vegetable|broth hühnerbrühe:chicken|broth wasser:water salz:salt käse:cheese hefe:yeast backpulver:baking|powder speisestärke:cornstarch semmelbrösel:breadcrumbs
paniermehl:breadcrumbs zitronen?:lemon zitronensaft:lemon|juice äpfel:apples apfel:apple pilze:mushrooms champignons:mushrooms gurken?:cucumber sellerie:celery schnittlauch:chives dill:dill kohl:cabbage spinat:spinach zucchini:zucchini auberginen?:eggplant
mandeln:almonds walnüsse:walnuts nüsse:nuts rosinen:raisins joghurt:yogurt schmand:sour|cream saure sahne:sour|cream stück:piece dosen?:can tassen?:cup becher:cup""",
    "es": """huevos?:eggs yemas?(?: de huevo)?:egg|yolks claras?(?: de huevo)?:egg|whites harina:flour az[uú]car:sugar mantequilla:butter manteca:lard leche:milk nata:cream crema de leche:cream aceite de oliva:olive|oil aceite:oil sal:salt pimienta:pepper
ajos?:garlic dientes? de ajo:garlic|cloves cebollas?:onion cebolletas?:green|onion tomates?:tomatoes papas?:potatoes patatas?:potatoes zanahorias?:carrots laurel:bay|leaf perejil:parsley cilantro:cilantro comino:cumin or[eé]gano:oregano canela:cinnamon
clavos?(?: de olor)?:cloves nuez moscada:nutmeg vinagre:vinegar lim[oó]n(?:es)?:lemon limas?:lime pollo:chicken pechugas?(?: de pollo)?:chicken|breast carne molida:ground|beef carne picada:ground|beef ternera:beef res:beef cerdo:pork tocino:bacon jam[oó]n:ham
at[uú]n:tuna bacalao:cod merluza:hake camarones:shrimp gambas:shrimp langostinos:shrimp arroz:rice frijoles:beans porotos:beans jud[ií]as verdes:green|beans jud[ií]as:beans garbanzos:chickpeas lentejas:lentils guisantes:peas arvejas:peas choclo:corn ma[ií]z:corn elote:corn
maizena:cornstarch levadura:yeast queso:cheese pan rallado:breadcrumbs pan:bread aguacates?:avocado palta:avocado piment[oó]n:paprika pimientos?:bell|pepper aj[ií]:chili|pepper chiles?:chili|pepper ajonjol[ií]:sesame|seeds almendras:almonds nueces:walnuts agua:water miel:honey
caldo:broth cucharadas?:tablespoons cucharaditas?:teaspoons tazas?:cups pizca:pinch""",
    "fr": """[oœ]e?ufs?:eggs jaunes? d.[oœ]e?ufs?:egg|yolks blancs? d.[oœ]e?ufs?:egg|whites farine:flour sucre:sugar beurre:butter lait:milk cr[eè]me fra[iî]che:sour|cream cr[eè]me:cream huile d.olive:olive|oil huile:oil sel:salt poivre:pepper ail:garlic gousses? d.ail:garlic|cloves
oignons?:onions [eé]chalotes?:shallots tomates?:tomatoes pommes de terre:potatoes carottes?:carrots laurier:bay|leaf persil:parsley thym:thyme vinaigre:vinegar citrons?:lemon poulet:chicken b[oœ]e?uf:beef porc:pork veau:veal agneau:lamb lardons?:bacon jambon:ham
saumon:salmon riz:rice lentilles:lentils pois chiches:chickpeas haricots verts:green|beans haricots:beans petits pois:peas levure:yeast fromage:cheese pain:bread amandes:almonds noix de muscade:nutmeg noix:walnuts eau:water miel:honey moutarde:mustard bouillon:broth
champignons:mushrooms courgettes?:zucchini poireaux?:leeks vin blanc:white|wine vin rouge:red|wine pinc[eé]e:pinch cuill[eè]res? [aà] soupe:tablespoons cuill[eè]res? [aà] caf[eé]:teaspoons verres?:glass""",
    "it": """uova:eggs uovo:egg tuorl[io]:egg|yolks albumi?:egg|whites farina:flour zucchero:sugar burro:butter latte:milk panna:cream olio(?: extra ?vergine)?(?: d.oliva| di oliva)?:olive|oil sale:salt pepe:pepper aglio:garlic spicchi? d.aglio:garlic|cloves cipoll[ae]:onion pomodor[oi]:tomatoes
pomodorini:cherry|tomatoes patat[ae]:potatoes carot[ae]:carrots sedano:celery alloro:bay|leaf prezzemolo:parsley basilico:basil rosmarino:rosemary noce moscata:nutmeg aceto:vinegar limon[ei]:lemon pollo:chicken manzo:beef maiale:pork vitello:veal pancetta:bacon prosciutto:ham
riso:rice ceci:chickpeas fagioli:beans lenticchie:lentils piselli:peas lievito:yeast formaggio:cheese parmigiano(?: reggiano)?:parmesan|cheese pecorino:pecorino|cheese pangrattato:breadcrumbs pane:bread mandorle:almonds noci:walnuts acqua:water miele:honey brodo:broth funghi:mushrooms
zucchin[ae]:zucchini melanzan[ae]:eggplant tonno:tuna acciughe:anchovies vino bianco:white|wine vino rosso:red|wine cucchiai:tablespoons cucchiaio:tablespoon cucchiaini?:teaspoons bicchier[ei]:glass peperoncino:chili|pepper peperon[ei]:bell|pepper q\\.? ?b\\.?:to|taste""",
    "nl": """eieren:eggs ei:egg eidooiers?:egg|yolks eierdooiers?:egg|yolks eiwit(?:ten)?:egg|whites bloem:flour suiker:sugar boter:butter melk:milk room:cream slagroom:whipping|cream olijfolie:olive|oil zonnebloemolie:sunflower|oil olie:oil zout:salt peper:pepper knoflook:garlic teen(?:tjes?)?:cloves tenen:cloves
uien:onions ui:onion sjalot(?:ten|jes)?:shallots lente-?ui(?:tjes|en)?:green|onions tomaten:tomatoes aardappel(?:en|s)?:potatoes wortel(?:s|en|tjes)?:carrots prei:leek selderij:celery laurier(?:blad|blaadjes)?:bay|leaves peterselie:parsley koriander:coriander komijn(?:poeder)?:cumin nootmuskaat:nutmeg
azijn:vinegar citroen(?:en)?:lemon citroensap:lemon|juice kip(?:filet)?:chicken|breast rundvlees:beef varkensvlees:pork gehakt:ground|beef spek(?:jes)?:bacon ham:ham zalm:salmon garnalen:shrimp rijst:rice bonen:beans kikkererwten:chickpeas linzen:lentils erwten:peas gist:yeast kaas:cheese paneermeel:breadcrumbs
brood:bread water:water honing:honey mosterd:mustard bouillon:broth champignons:mushrooms paprika:bell|pepper paprikapoeder:paprika|powder gember:ginger eetlepels?:tablespoons theelepels?:teaspoons snufje:pinch sojasaus:soy|sauce ketjap:soy|sauce""",
    "ru": """яйц[оа]:eggs яиц:eggs желт(?:ок|ка|ки|ков):egg|yolks белк(?:а|и|ов):egg|whites мук[аиу]:flour сахара?:sugar масло сливочное:butter сливочного масла:butter сливочное масло:butter растительного масла:vegetable|oil растительное масло:vegetable|oil масло растительное:vegetable|oil
оливковое масло:olive|oil оливкового масла:olive|oil молок[оа]:milk сметан[аы]:sour|cream творога?:cottage|cheese сливки:cream сливок:cream соль:salt соли:salt перец:pepper чеснока?:garlic зубчик(?:а|ов)?:cloves лук репчатый:onion репчатый лук:onion лука?:onion картофел[ья]:potatoes картошка:potatoes
морков[ьи]:carrots свёкл[аы]:beets свекл[аы]:beets капуст[аы]:cabbage помидор(?:ы|ов|а)?:tomatoes огур(?:ец|цы|цов|ца):cucumbers лавровый лист:bay|leaf петрушк[аи]:parsley укропа?:dill уксуса?:vinegar лимона?:lemon говядин[аы]:beef свинин[аы]:pork куриц[аы]:chicken куриное филе:chicken|breast
рис:rice риса:rice гречк[аи]:buckwheat дрожж(?:и|ей):yeast сыра?:cheese хлеба?:bread вод[аы]:water мёда?:honey меда?:honey горчиц[аы]:mustard грибы:mushrooms грибов:mushrooms стакан(?:а|ов)?:cups щепотк[аи]:pinch по вкусу:to|taste""",
}
_RULES = {}
for _lang, _text in _WORDS.items():
    # Entradas têm a forma origem:destino; "|" no destino é espaço e uma origem pode ter espaços.
    pairs = re.findall(r"(\S.*?)(?<!\(\?):(\S+)(?:\s+|$)", _text)
    pairs.sort(key=lambda p: -len(p[0]))
    _RULES[_lang] = [(re.compile(rf"(?<!\w){src.strip()}(?!\w)", re.I), dst.replace("|", " ")) for src, dst in pairs]


def prepare(lang, line):
    """A linha de ingrediente com os alimentos comuns já em inglês."""
    for rx, to in _RULES.get(lang, ()):
        line = rx.sub(to, line)
    return line


RUDE = re.compile(r"\b(fuck\w*|shit\w*|bitch\w*|cunts?|whores?|pussy|faggots?|foda\w*|merdas?|caralhos?|bucetas?|putas?|porra)\b", re.I)
