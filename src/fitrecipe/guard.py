"""Conferência por código, frase a frase, antes de a pessoa ler. Custa microssegundos, então a resposta pode ser transmitida ao vivo."""
import re

from .text import detect_language, fold, numbers

# Assuntos em que um erro machuca: a resposta inteira passa por um segundo modelo antes de aparecer.
RISKY = re.compile(r"\b(alerg\w*|anafila\w*|celiac\w*|diabet\w*|gravid\w*|gestante\w*|amament\w*|renal|rins|kidney\w*|dialise|dialysis|pregnan\w*|breastfe\w*|hipertens\w*|hypertens\w*|"
                   r"medica(?:mento|cao|tion)\w*|remedio\w*|anorexi\w*|bulimi\w*|intoxica\w*|food poisoning|salmonel\w*|botulis\w*|bebes?|baby|infant|toddler|cancer|quimioterapia|chemotherapy|"
                   r"cru[as]?|raw|estragad\w*|spoiled|vencid\w*|expired)\b")
_PROMISE = re.compile(r"\b(?:e|sao|esta|fica|is|are|it's) (?:\w+ )?(?:100% |totalmente |completamente |completely |totally |perfectly )?(?:segur[oa]s?|safe) (?:para|for|to)\b[^.]*\b(?:alerg|celiac|allerg)|"
                      r"\b(?:sem (?:nenhum )?risco|risk[- ]free|no risk)\b")
_ESTIMATE = re.compile(r"\b(cerca de|aproximad\w*|estimativa|estimad\w*|por volta|mais ou menos|uns|umas|quase|about|around|approx\w*|roughly|estimate\w*|nearly)\b|[~≈]")
_AMOUNT = re.compile(r"(\d+(?:[.,]\d+)*)\s*(?:g|gramas?|grams?|mg|µg|μg|mcg)?\s*(?:de |of )?(kcal|calorias?|calories|proteinas?|protein|carboidratos?|carbs?|carbohydrates?|gorduras?|fat|fibras?|fib(?:er|re)|calcio|calcium|"
                     r"vitamina? (?:[acdek]|b\d+)|sodio|sodium|ferro|iron|magnesi(?:o|um)|potassi(?:o|um)|zinco?|selenio|selenium|folatos?|folate)\b")
ABBREV = r"(?<!\bapprox)(?<!\baprox)(?<!\bmin)(?<!\bmáx)(?<!\bmax)(?<!\bex)(?<!\bSt)(?<!\bno)(?<!\d)"
END = re.compile(rf"(?:{ABBREV}[.!?]|(?<=\d)[.](?=\s)|[!?])[\"')\]*]*\s+|\n+")


def known(recipes, question):
    """Todos os números que a resposta pode citar."""
    out = {float(v) for r in recipes for d in (r["per_serving"], r["total"], r.get("high_in") or {}) for v in d.values()}
    out |= {float(r[k]) for r in recipes for k in ("servings", "minutes") if r.get(k)}
    for r in recipes:
        text = " ".join([r["title"], *r["ingredients"], *r.get("steps", [])])
        out |= numbers(text, "en") | numbers(text, "pt")
    return out | numbers(question, detect_language(question) or "pt")


def _off(x, allowed):
    return x > 3 and not any(abs(x - k) <= max(.51, k * .01) for k in allowed)


def invented(text, lang, allowed):
    """Números do texto que não estão nos dados, com folga para arredondamento."""
    return sorted(x for x in numbers(re.sub(r"\[[\d, ]+\]", " ", text), lang) if _off(x, allowed))


def problem(sentence, lang, allowed, strict):
    """Motivo para segurar a frase, ou "" se ela pode sair.

    strict (busca): nenhum número fora dos dados. Conversa: só números de nutrição, e uma estimativa declarada passa."""
    plain = fold(sentence)
    if _PROMISE.search(plain):
        return "safety promise"
    if strict:
        bad = invented(sentence, lang, allowed)
        return f"numbers not in the data: {bad}" if bad else ""
    if _ESTIMATE.search(plain):
        return ""
    values = [v for m in _AMOUNT.finditer(plain) for v in numbers(m[1], lang)]
    bad = [v for v in values if _off(v, allowed)]
    return f"nutrition not in the data: {bad}" if bad else ""


class Gate:
    """Recebe o texto aos pedaços e libera uma frase de cada vez, já conferida."""

    def __init__(self, check, emit):
        self.check, self.emit, self.rest, self.sent, self.held = check, emit, "", [], []

    def feed(self, piece):
        self.rest += piece
        while m := END.search(self.rest):
            self._release(self.rest[:m.end()])
            self.rest = self.rest[m.end():]

    def close(self):
        self._release(self.rest)
        self.rest = ""
        return "".join(self.sent).strip()

    def _release(self, sentence):
        if not sentence.strip():
            if self.sent and sentence:
                self.sent.append(sentence)
                self.emit(sentence)
            return
        why = self.check(sentence)
        if why:
            self.held.append(f"{why}: {sentence.strip()[:80]}")
        else:
            self.sent.append(sentence)
            self.emit(sentence)
