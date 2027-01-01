"""Mede a velocidade do site no ar. Uso: python scripts/bench.py [http://127.0.0.1:8000] [conexões]"""
import statistics, sys, threading, time, urllib.parse

import httpx

QUERIES = ["", "frango", "frango com mais de 30 g de proteína sem lactose", "snack proteico até 250 kcal", "comida norueguesa", "salada de atum", "chicken curry", "vegan soup under 300 kcal",
           "sopa de lentilha", "salmão", "mexican beef low carb", "arroz integral", "camarão até 400 kcal", "breakfast high in calcium", "tofu", "peru com batata-doce"]


def main(base="http://127.0.0.1:8000", users=16, seconds=8):
    times, lock, stop = [], threading.Lock(), time.time() + seconds

    def user(n):
        mine, i = [], n
        with httpx.Client(base_url=base, trust_env=False) as c:
            while time.time() < stop:
                t = time.perf_counter()
                c.get("/api/search?" + urllib.parse.urlencode({"q": QUERIES[i % len(QUERIES)], "kcal_max": 400 + i % 600})).raise_for_status()
                mine.append((time.perf_counter() - t) * 1000)
                i += 1
        with lock:
            times.extend(mine)

    with httpx.Client(base_url=base, trust_env=False) as c:  # uma pessoa por vez
        alone = []
        for i in range(200):
            t = time.perf_counter()
            c.get("/api/search?" + urllib.parse.urlencode({"q": QUERIES[i % len(QUERIES)], "fat_max": 5 + i})).raise_for_status()
            alone.append((time.perf_counter() - t) * 1000)
    stop = time.time() + seconds
    crowd = [threading.Thread(target=user, args=(i * 37,)) for i in range(users)]
    [x.start() for x in crowd]
    [x.join() for x in crowd]
    q = lambda v, p: statistics.quantiles(v, n=100)[p - 1]
    print(f"1 pessoa: mediana {q(alone, 50):.1f} ms, p95 {q(alone, 95):.1f} ms")
    print(f"{users} ao mesmo tempo: {len(times) / seconds:.0f} buscas/s, mediana {q(times, 50):.1f} ms, p95 {q(times, 95):.1f} ms")


if __name__ == "__main__":
    main(*sys.argv[1:2], **({"users": int(sys.argv[2])} if len(sys.argv) > 2 else {}))
