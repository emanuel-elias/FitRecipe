"""Copia as receitas para um arquivo Parquet, para análise em pandas, DuckDB ou Polars. O site não usa este arquivo.

Uso: pip install -e ".[data]" && python scripts/export_parquet.py [--out data/receitas.parquet]
"""
import argparse
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from fitrecipe.config import DB
from fitrecipe.index import connect, micro
from fitrecipe.nutrients import MICRO

LISTS = ("ingredients_en", "ingredients_pt", "steps_en", "steps_pt")  # JSON no banco, listas no Parquet
WORDS = ("cuisines", "tags", "proteins")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DB.with_name("receitas.parquet"))
    out = ap.parse_args().out
    rows = [dict(r) for r in connect(DB).execute("SELECT * FROM recipes ORDER BY id")]
    for r in rows:
        shares = micro(r.pop("micro"))
        r.update({f"vd_{k}": shares.get(k) for k in MICRO})  # parte do valor diário por porção: 0.3 = 30%
        r.update({k: json.loads(r[k]) if r[k] else None for k in LISTS}, **{k: r[k].split() for k in WORDS})
        for k in ("partial", "photo_exact"):
            r[k] = bool(r[k])
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, out, compression="zstd", compression_level=12)
    print(f"{out}: {table.num_rows} receitas, {table.num_columns} colunas, {out.stat().st_size / 1e6:.0f} MB")
