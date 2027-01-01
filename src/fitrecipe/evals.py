"""Mede se a busca devolve receitas que cumprem o pedido, e em quanto tempo. Cada caso descreve o que TODO resultado precisa cumprir."""
import json
import statistics

from .config import ROOT
from .nutrition import norm
from .pipeline import build
from .router import ModelError


def ok(q, r):
    """Um resultado cumpre o caso?"""
    text = norm(" ".join([r["title"], *r["ingredients"]]))
    lim = q.get("max", {}), q.get("min", {})
    return (all(r[k] is not None and r[k] <= v for k, v in lim[0].items()) and all(r[k] is not None and r[k] >= v for k, v in lim[1].items())
            and all(t in r["tags"] for t in q.get("tags", [])) and (not q.get("proteins") or set(q["proteins"]) & set(r["proteins"]))
            and (not q.get("cuisines") or set(q["cuisines"]) & set(r["cuisines"]))
            and (not q.get("any") or any(w in text for w in q["any"])) and not any(w in text for w in q.get("none", [])))


def main(profile, min_accuracy=0):
    pipe, good, n, first = build(profile), 0, 0, []
    pipe.answers = None  # o cache esconderia a velocidade e os erros do modelo
    for path in sorted((ROOT / "evals").glob("questions.*.jsonl")):
        lang = path.name.split(".")[1]
        for line in path.read_text(encoding="utf-8").splitlines():
            q = json.loads(line)
            n += 1
            try:
                r = pipe.ask(q["question"], lang)
                rows = [pipe.store.get(x["id"], lang) for x in r.recipes]
                bad = [x["title"] for x in rows if not ok(q, x)]
                passed = bool(rows) and not bad and not r.abstained
                why = "nada encontrado" if not rows else f"fora do pedido: {bad[:2]}" if bad else "resposta recusada" if r.abstained else ""
                first += [r.first_word] if r.first_word else []
            except ModelError as e:
                passed, why = False, str(e)
            good += passed
            print(f"  {'PASSOU' if passed else 'FALHOU'}  [{lang}] {q['question']}  {why}")
    speed = f", primeira frase em {statistics.median(first):.2f} s (mediana)" if first else ""
    print(f"\n{profile}: {good}/{n} ({good / n:.0%}){speed}")
    return int(good / n < min_accuracy)
