import re
import unicodedata
from collections import Counter

STOPWORDS = set(
    "a an and any are as at be been before both but by can could did do does each for from get had "
    "has have how i if in into is it its long many may more much must need of on one or our out "
    "per should so than that the their them then there these they this to under until up was we "
    "were what when where which who whom whose why will with would you your "
    # Portuguese, without accents
    "ao aos com como da das de dos e em essa esse esta este eu foi isso mais meu minha na nas nos "
    "o os ou para pela pelo pode podem por posso qual quais quando quantas quanto quantos que quem "
    "sao se ser seu sua tem tenho um uma".split()
)

# Words that tell the languages apart. Words shared by two of them are left out.
MARKERS = {
    "en": "the who what when where which how is are of to and for my can does must with within "
          "only not be by from after it you your an this that often many long",
    "pt": "o os um uma e em da dos das na nos nas ao pelo pela com nao sao quem qual quais "
          "quando onde quanto quantos quantas voce meu minha seu sua ate apos depois tem tenho "
          "posso pode devo deve ser foi mais isso apenas somente dias horas",
    "es": "el la los las un una y en del al con son quien cual cuales cuando donde cuanto cuantos "
          "usted mi su hasta despues tiene tengo puedo puede debo debe fue solo dias horas",
}
MARKERS = {lang: set(words.split()) for lang, words in MARKERS.items()}
LANGUAGES = {"en": "English", "pt": "Brazilian Portuguese", "es": "Spanish"}

NUMBER_WORDS = {
    word: number for words in (
        "_ _ two three four five six seven eight nine ten eleven twelve",
        "_ _ dois tres quatro cinco seis sete oito nove dez onze doze",
        "_ _ duas",
    ) for number, word in enumerate(words.split()) if word != "_"
}


def fold(text: str) -> str:
    """Lower case, without accents: 'Não' -> 'nao'."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def detect_language(text: str) -> str | None:
    """'en', 'pt' or 'es'. None when there is not enough evidence, such as a person's name."""
    words = Counter(re.findall(r"[a-z]+", fold(text)))
    scores = {lang: sum(words[w] for w in markers) for lang, markers in MARKERS.items()}
    scores["pt"] += 2 * len(re.findall(r"[ãõç]", text.lower()))
    scores["es"] += 2 * len(re.findall(r"[ñ¿¡]", text.lower()))
    (best, top), (_, second) = Counter(scores).most_common(2)
    return best if top > second else None


def stem(word: str) -> str:
    """Tiny suffix stripper: enough to match 'refunds' with 'refunded'."""
    for suffix in ("ing", "ied", "ies", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word.rstrip("e")


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[^\W_]+", fold(text))
    return [stem(w) for w in words if w not in STOPWORDS]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def numbers(text: str, language: str | None = "en") -> set[float]:
    """Numbers in a text, by value, so that languages can be compared.

    1,234.50 in English and 1.234,50 in Portuguese are the same. 'two weeks' counts as 2.
    'one' and 'um' are ignored because they are usually articles or pronouns.
    """
    thousands, decimal = (".", ",") if language in {"pt", "es"} else (",", ".")
    t, d = re.escape(thousands), re.escape(decimal)
    digits = re.findall(rf"\d{{1,3}}(?:{t}\d{{3}})+(?:{d}\d+)?(?!\d)|\d+(?:{d}\d+)?", text)
    values = {float(n.replace(thousands, "").replace(decimal, ".")) for n in digits}
    return values | {float(NUMBER_WORDS[w]) for w in re.findall(r"[a-z]+", fold(text))
                     if w in NUMBER_WORDS}
