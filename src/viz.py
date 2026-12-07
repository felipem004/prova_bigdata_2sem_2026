"""
Estágio viz — Visualização: adiciona pct_share ao dataset de top categorias.

Lê top_categories.csv (saída do estágio dw) e calcula a participação
percentual de cada categoria sobre o total de receita do arquivo de entrada.

pct_share = revenue / soma_total_revenue * 100 (2 casas decimais)

Saída: dashboard_dataset.csv — cabeçalho category,revenue,rank,pct_share
Ordenação: rank crescente.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def build_dashboard(input_path: Path) -> list[tuple[str, float, int, float]]:
    """
    Lê top_categories.csv e retorna lista com pct_share calculado.
    """
    rows: list[tuple[str, float, int]] = []

    with input_path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append((row["category"], float(row["revenue"]), int(row["rank"])))

    total = sum(rev for _, rev, _ in rows)

    result: list[tuple[str, float, int, float]] = []
    for category, revenue, rank in rows:
        pct_share = (revenue / total * 100) if total else 0.0
        result.append((category, revenue, rank, pct_share))

    # Mantém ordenação por rank
    result.sort(key=lambda x: x[2])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="viz dashboard dataset")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = build_dashboard(Path(args.input))

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["category", "revenue", "rank", "pct_share"])
        for category, revenue, rank, pct_share in rows:
            writer.writerow([category, f"{revenue:.2f}", rank, f"{pct_share:.2f}"])


if __name__ == "__main__":
    main()
