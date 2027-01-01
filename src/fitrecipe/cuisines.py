"""Cozinhas do mundo: código, nomes em PT e EN, região, e as pistas que dizem de onde é um prato."""
import re

# código | português | inglês | região | palavras-chave do Food.com | gentílicos em inglês | pratos de nome inconfundível
_TABLE = r"""
br|Brasileira|Brazilian|latin|Brazilian|brazil\w*|feijoada|moqueca|p[aã]o de queijo|brigadeiro|coxinha|farofa|churrasco|picanha|vatap[aá]|caipirinha|tutu
mx|Mexicana|Mexican|latin|Mexican|mexic\w*|enchiladas?|quesadillas?|guacamole|pozole|posole|tamales?|chilaquiles|huevos rancheros|carnitas|mole poblano|tostadas?|pico de gallo|ceviche mexicano|elote|carne asada|barbacoa|(?:corn|flour|wheat) tortillas?|soft tacos
co|Colombiana|Colombian|latin|Colombian|colombian?|ajiaco|sancocho|bandeja paisa|arepas? colombianas?
ar|Argentina|Argentinian|latin|Argentinian|argentin\w*|chimichurri|locro|carbonada criolla|matambre
pe|Peruana|Peruvian|latin|Peruvian|peruvian?|lomo saltado|aji de gallina|causa lime[nñ]a|papas? a la huanca[ií]na
cl|Chilena|Chilean|latin|Chilean|chilean?|pastel de choclo|pebre
ve|Venezuelana|Venezuelan|latin|Venezuelan|venezuelan?|pabell[oó]n criollo|hallacas?|cachapas?
ec|Equatoriana|Ecuadorian|latin|Ecuadorean|ecuador\w*|llapingachos?|encebollado
bo|Boliviana|Bolivian|latin|Bolivian|bolivian?|salte[nñ]as?
uy|Uruguaia|Uruguayan|latin|Uruguayan|uruguay\w*|chivito
py|Paraguaia|Paraguayan|latin|Paraguayan|paraguay\w*|chipa guaz[uú]
cr|Costa-riquenha|Costa Rican|latin|Costa Rican|costa rican?|gallo pinto|casado
pa|Panamenha|Panamanian|latin||panamanian?|panama
ni|Nicaraguense|Nicaraguan|latin||nicaragu\w*|vigor[oó]n|nacatamal\w*
gt|Guatemalteca|Guatemalan|latin|Guatemalan|guatemalan?|pepi[aá]n
hn|Hondurenha|Honduran|latin|Honduran|hondur\w*|baleadas?
sv|Salvadorenha|Salvadoran|latin|Salvadoran|salvador[ae]\w*|pupusas?
cu|Cubana|Cuban|latin|Cuban|cuban?|ropa vieja|picadillo|cubanos?
pr|Porto-riquenha|Puerto Rican|latin|Puerto Rican|puerto rican?|mofongo|arroz con gandules
do|Dominicana|Dominican|latin|Dominican|dominican?(?! ginger)|la bandera|mang[uú]
jm|Jamaicana|Jamaican|latin|Jamaican|jamaican?|jerk chicken|jerk pork|callaloo
ht|Haitiana|Haitian|latin|Haitian|haitian?|griot
us|Americana|American|north|Southwestern U.S.;Cajun;Creole;Tex Mex;Hawaiian;Pennsylvania Dutch;Native American|southwestern|cajun|creole|tex-mex|hawaiian|texas|louisiana|new england|kansas city|philly|gumbo|jambalaya|cornbread|coleslaw|sloppy joes?|buffalo (?:wings?|chicken)|mac(?:aroni)? (?:and|&|n'?) cheese|clam chowder|cobb salad|meatloaf|biscuits and gravy|pulled pork
ca|Canadense|Canadian|north|Canadian|canadian?|poutine|tourti[eè]re|nanaimo
it|Italiana|Italian|europe||italian?|risotto|lasagn[ae]s?|minestrone|caprese|bruschetta|frittata|gnocchi|polenta|piccata|marsala|cacciatore|parmigiana|carbonara|bolognese|puttanesca|osso buco|ossobuco|cioppino|tiramisu|panna cotta|focaccia|ciabatta|pasta e fagioli|primavera|saltimbocca|florentine|biscotti|cannelloni|manicotti|penne|fettuccine|linguine|ravioli|prosciutto|tuscan|sicilian|milanese
fr|Francesa|French|europe||french(?! (?:fr(?:y|ies)|toast|bread|bean|onion dip))|ratatouille|coq au vin|bouillabaisse|quiche|ni[cç]oise|proven[cç]al\w*|cassoulet|crepes?|souffl[eé]|bourguignonn?e?|cr[eè]me br[uû]l[eé]e|vichyssoise|blanquette|bearnaise|tarte tatin|pot[- ]au[- ]feu|croque
es|Espanhola|Spanish|europe|Spanish|spanish|spain|paella|gazpacho|tortilla espa[nñ]ola|patatas bravas|romesco|salmorejo|pisto|fabada|albondigas|sangria
pt|Portuguesa|Portuguese|europe|Portuguese|portugu\w*|caldo verde|bacalhau|piri[- ]piri|cataplana|francesinha
gb|Britânica|British|europe|Scottish;Welsh|british|english(?! (?:muffin|cucumber|pea|mustard|walnut))|scottish|scotch broth|welsh|shepherd'?s pie|cottage pie|fish (?:and|&|n'?) chips|toad in the hole|yorkshire|cornish|haggis|cock[- ]a[- ]leekie|scones?|kedgeree|bubble and squeak|cullen skink|lancashire hot ?pot|ploughman\w*|coronation chicken
ie|Irlandesa|Irish|europe|Irish|irish|colcannon|soda bread|champ|boxty
de|Alemã|German|europe|German|german|bavarian|sauerbraten|schnitzel|spaetzle|sp[aä]tzle|rouladen|sauerkraut|kartoffel\w*
at|Austríaca|Austrian|europe|Austrian|austrian?|viennese|wiener schnitzel|sachertorte|kaiserschmarrn
ch|Suíça|Swiss|europe|Swiss|swiss(?! (?:cheese|chard|steak))|r[oö]sti|muesli|bircher|fondue|raclette
nl|Holandesa|Dutch|europe|Dutch|dutch(?! oven)|stamppot|hutspot|erwtensoep|bitterballen
be|Belga|Belgian|europe|Belgian|belgian?|waterzooi|carbonnade\w*
se|Sueca|Swedish|nordic|Swedish|swedish|sweden|gravlax|janssons?
no|Norueguesa|Norwegian|nordic|Norwegian|norwegian?|norway|lefse|f[aå]rik[aå]l|lutefisk|fiskeboller|lapskaus
dk|Dinamarquesa|Danish|nordic|Danish|danish(?! (?:blue|pastry))|denmark|sm[oø]rrebr[oø]d|frikadeller|[aæ]bleskiver|r[oø]dk[aå]l
fi|Finlandesa|Finnish|nordic|Finnish|finnish|finland|lohikeitto|karjalan\w*|pulla|mustikka\w*
is|Islandesa|Icelandic|nordic|Icelandic|icelandic?|skyr|plokkfiskur
ru|Russa|Russian|east|Russian|russian?|borscht|borsch|stroganoff|stroganov|blini|pelmeni|solyanka|shchi|okroshka|kasha|syrniki|olivier salad
ua|Ucraniana|Ukrainian|east||ukrain\w*|varenyky|chicken kiev|chicken kyiv|holubtsi
by|Bielorrussa|Belarusian|east||belarus\w*|draniki|machanka
pl|Polonesa|Polish|east|Polish|polish|poland|pierogi|bigos|golabki|kielbasa|zurek
cz|Tcheca|Czech|east|Czech|czech|bohemian|sv[ií][cč]kov[aá]|kol[aá][cč]\w*
hu|Húngara|Hungarian|east|Hungarian|hungarian?|goulash|gulyas|paprikash|l[aá]ng[oo]s|lecso
ro|Romena|Romanian|east|Romanian|romanian?|mamaliga|mititei|sarmale
bg|Búlgara|Bulgarian|east|Bulgarian|bulgarian?|shopska|tarator|banitsa
rs|Sérvia e dos Bálcãs|Serbian and Balkan|east|Serbian|serbian?|croatian?|bosnian?|balkan|albanian?|cevap[cč]i[cć]i|ajvar|burek
ge|Georgiana|Georgian|east|Georgian|kharcho|khachapuri|satsivi|lobio|chakhokhbili
md|Moldava|Moldovan|east||moldovan?|moldavian?
lv|Letã|Latvian|east||latvian?
lt|Lituana|Lithuanian|east||lithuanian?|cepelinai|[sš]altibar[sš][cč]iai
am|Armênia|Armenian|east|Armenian|armenian?
az|Azerbaijana|Azerbaijani|east||azerbaijan\w*|dovga|dushbara
gr|Grega|Greek|mediterranean|Greek|greek(?! yogh?urt)|souvlaki|moussaka|tzatziki|spanakopita|gyros?|avgolemono|pastitsio|dolma(?:des)?|horiatiki|santorini
tr|Turca|Turkish|middleeast|Turkish|turkish|menemen|k[oö]fte|imam bayildi|ayran|cacik|pide|lahmacun
lb|Libanesa|Lebanese|middleeast|Lebanese|leban\w*|tabbouleh|tabouli|tabouleh|fattoush|kibbeh|baba ga?n\w+|labneh|e?sfihas?|sfeeha|mujadd?arah?
sy|Síria|Syrian|middleeast|Syrian|syrian?|muhammara|pita bread
ps|Palestina|Palestinian|middleeast|Palestinian|palestinian?|maqluba|musakhan
jo|Jordaniana|Jordanian|middleeast|Jordanian|jordanian?|mansaf
iq|Iraquiana|Iraqi|middleeast|Iraqi|iraqi?
ir|Persa|Persian|middleeast|Iranian|iranian?|persian(?! cucumber)|ghormeh sabzi|fesenjan|tahdig|joojeh|koresh\w*
il|Israelense|Israeli|middleeast|Israeli|israeli(?! couscous)|shakshuka|sabich
sa|Saudita e do Golfo|Saudi and Gulf|middleeast|Saudi Arabian|saudi|kabsa|omani|emirati|kuwaiti|machboos|mandi
ye|Iemenita|Yemeni|middleeast||yemen\w*|saltah|fahsa|zurbian|sahawiq|zhug|bint al[- ]sahn
eg|Egípcia|Egyptian|africa|Egyptian|egypt\w*|koshar[iy]|ful medames|molokhia|dukkah
ma|Marroquina|Moroccan|africa|Moroccan|morocc\w*|tagine|tajine|harira|chermoula|zaalouk
tn|Tunisiana|Tunisian|africa|Tunisian|tunisian?|brik
dz|Argelina|Algerian|africa|Algerian|algerian?
sd|Sudanesa|Sudanese|africa|Sudanese|sudan\w*
so|Somali|Somali|africa|Somalian|somali\w*
et|Etíope|Ethiopian|africa|Ethiopian|ethiopian?|doro wat|injera|misir wot|berbere
ng|Nigeriana|Nigerian|africa|Nigerian|nigerian?|jollof|egusi|suya|moin moin|akara
gh|Ganesa|Ghanaian|africa|Ghanaian|ghana\w*|waakye|kelewele|red red
sn|Senegalesa|Senegalese|africa|Senegalese|senegal\w*|thieboudienne|yassa
ke|Queniana|Kenyan|africa|Kenyan|kenyan?|sukuma wiki|ugali|githeri
cm|Camaronesa|Cameroonian|africa||cameroon\w*|ndol[eé]
za|Sul-africana|South African|africa|South African|south african?|bobotie|chakalaka|bunny chow
cn|Chinesa|Chinese|asia|Chinese;Szechuan;Cantonese;Hunan;Chinese New Year|chinese|china|szechuan|sichuan|cantonese|hunan|kung pao|chow mein|lo mein|chop suey|mapo|egg drop|egg foo yung|hot (?:and|&|n'?) sour soup|moo shu|general tso'?s?|mongolian beef|char siu|wontons?|congee|dan dan|orange chicken|cashew chicken
tw|Taiwanesa|Taiwanese|asia|Taiwanese|taiwan\w*
jp|Japonesa|Japanese|asia|Japanese|japan\w*|sushi|sashimi|miso soup|ramen|udon|soba|tempura|okonomiyaki|yakitori|sukiyaki|onigiri|gyudon|oyakodon|tonkatsu|teriyaki|edamame|donburi|chawanmushi
kr|Coreana|Korean|asia|Korean|korean?|bibimbap|bulgogi|kimchi|japchae|jjigae|kimbap|gimbap|galbi|kalbi
mn|Mongol|Mongolian|asia|Mongolian|buuz|khuushuur
vn|Vietnamita|Vietnamese|asia|Vietnamese|vietnam\w*|pho|banh mi|nuoc cham|summer rolls?|b[uú]n cha
th|Tailandesa|Thai|asia|Thai|thai|thailand|pad thai|tom yum|tom kha|massaman|som tam|larb|panang
la|Laosiana|Laotian|asia|Laotian|laotian?
kh|Cambojana|Cambodian|asia|Cambodian|cambodian?|khmer|amok
mm|Birmanesa|Burmese|asia|Burmese|burm\w*
my|Malaia|Malaysian|asia|Malaysian|malaysian?|laksa|nasi lemak|rendang|singapore\w*
id|Indonésia|Indonesian|asia|Indonesian|indonesian?|nasi goreng|gado[- ]gado|satay|sambal|balinese|soto ayam|tempe\b
ph|Filipina|Filipino|asia|Filipino|filipin\w*|philippine\w*|adobo chicken|chicken adobo|pork adobo|sinigang|pancit|lumpia|tinola
in|Indiana|Indian|southasia|Indian|indian(?! ocean| river)|tandoori|tikka|masala|biryani|dal|dahl|daal|raita|paneer|vindaloo|korma|saag|palak|chana|aloo|naan|samosas?|idli|dosa|rasam|sambar|kheer|poha|upma|khichdi|rogan josh|mulligatawny|punjabi|kerala|goan|bengali
pk|Paquistanesa|Pakistani|southasia|Pakistani|pakistan\w*|nihari|haleem|karahi|seekh
bd|Bengalesa|Bangladeshi|southasia|Bangladeshi|bangladesh\w*|bhuna
lk|Cingalesa|Sri Lankan|southasia|Sri Lankan|sri lankan?|kottu|pol sambol
np|Nepalesa|Nepali|southasia|Nepalese|nepal\w*|tibetan|momos?
af|Afegã|Afghan|southasia|Afghan|afghan\w*|kabuli|bolani|mantu
uz|Uzbeque|Uzbek|southasia||uzbek\w*|lagman|dimlama|shurpa|plov
kz|Cazaque|Kazakh|southasia||kazakh\w*|beshbarmak
au|Australiana|Australian|oceania|Australian|australian?|aussie|lamington|anzac|damper
nz|Neozelandesa|New Zealander|oceania|New Zealand|new zealand|kiwi burger|hangi
pf|Polinésia|Polynesian|oceania|Polynesian|polynesian?|tahitian?|samoan?|poisson cru
"""
REGIONS = {"latin": ("América Latina e Caribe", "Latin America and Caribbean"), "north": ("América do Norte", "North America"),
           "europe": ("Europa Ocidental", "Western Europe"), "nordic": ("Países nórdicos", "Nordic countries"),
           "east": ("Leste Europeu", "Eastern Europe"), "mediterranean": ("Mediterrâneo", "Mediterranean"),
           "middleeast": ("Oriente Médio", "Middle East"), "africa": ("África", "Africa"), "asia": ("Leste e Sudeste Asiático", "East and Southeast Asia"),
           "southasia": ("Sul e centro da Ásia", "South and Central Asia"), "oceania": ("Oceania", "Oceania"),
           "muslim": ("Países de maioria muçulmana", "Muslim-majority countries")}
MUSLIM = {"tr", "sy", "ps", "jo", "iq", "ir", "sa", "eg", "ma", "tn", "dz", "sd", "so", "sn", "my", "id", "pk", "bd", "af", "lb", "ye", "uz", "kz", "az"}
CUISINES, _KEY, _RULES = {}, {}, []
for _line in _TABLE.strip().splitlines():
    code, pt, en, region, keys, *clues = _line.split("|")
    # O alternador de regex também é "|": tudo depois da 5ª coluna é uma expressão só.
    CUISINES[code] = {"pt": pt, "en": en, "region": region}
    _KEY.update({k: code for k in keys.split(";") if k})
    _RULES.append((code, re.compile(rf"\b(?:{'|'.join(clues)})\b", re.I)))
_GENERIC = re.compile(r"\b(?:style|inspired|ish)\b", re.I)


def region_codes(region):
    return sorted(MUSLIM) if region == "muslim" else [c for c, x in CUISINES.items() if x["region"] == region]


def find(title="", keywords=(), context=""):
    """Códigos das cozinhas de um prato, do indício mais forte ao mais fraco: palavra-chave da fonte, título, contexto."""
    out = [_KEY[k] for k in keywords if k in _KEY]
    out += [c for c, rx in _RULES if rx.search(title)]
    if not out and context:
        out += [c for c, rx in _RULES if rx.search(context)][:1]
    return list(dict.fromkeys(out))[:3]
