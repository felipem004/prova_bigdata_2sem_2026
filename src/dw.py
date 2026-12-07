"""
Estágio dw — Data Warehouse: ranking das top categorias.

Lê revenue_by_category.csv (saída do estágio sql) e gera as 5 categorias
de maior receita com rank. Empate de receita: category crescente (alfabético).

Saída: top_categories.csv — cabeçalho category,revenue,rank
Ordenação: rank crescente. revenue com 2 casas decimais.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


TOP_N = 5


def rank_categories(input_path: Path) -> list[tuple[str, float, int]]:
    """
    Lê o CSV de receita por categoria e retorna as top N com rank.
    Critério: revenue desc; empate → category asc.
    """
    rows: list[tuple[str, float]] = []

    with input_path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append((row["category"], float(row["revenue"])))

    # Ordena: revenue desc, category asc em empate
    rows.sort(key=lambda x: (-x[1], x[0]))

    # Pega top N (ou todas se houver menos de N)
    top = rows[:TOP_N]

    # Atribui rank a partir de 1
    return [(cat, rev, rank + 1) for rank, (cat, rev) in enumerate(top)]


def main() -> None:
    parser = argparse.ArgumentParser(description="dw top categories")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    results = rank_categories(Path(args.input))

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["category", "revenue", "rank"])
        for category, revenue, rank in results:
            writer.writerow([category, f"{revenue:.2f}", rank])


if __name__ == "__main__":
    main()
