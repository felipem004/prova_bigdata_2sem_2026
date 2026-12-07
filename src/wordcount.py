"""
Estágio wordcount — paradigma MapReduce explícito (Hadoop/HDFS tema).

Conta a frequência de cada palavra em titles.txt usando as etapas
explícitas do modelo MapReduce:
  1. map    → emite (palavra, 1) para cada token
  2. shuffle/sort → agrupa por chave (simulado com groupby em memória)
  3. reduce → soma os valores de cada chave

Para a amostra (10 títulos), o processamento ocorre em um único processo.
A estrutura map/shuffle/reduce está explícita para cumprir o requisito de
competência do tema; em escala, o mesmo padrão seria distribuído no Spark
(via RDD.flatMap + reduceByKey) ou num cluster Hadoop real.

Saída: wordcount.csv — cabeçalho word,count
Ordenação: count decrescente; empate → word crescente.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import operator
from pathlib import Path
from typing import Iterator


# ---------------------------------------------------------------------------
# Etapas do MapReduce
# ---------------------------------------------------------------------------

def mapper(line: str) -> Iterator[tuple[str, int]]:
    """Emite (token, 1) para cada palavra da linha."""
    for token in line.split():
        yield token, 1


def shuffle_and_sort(
    pairs: list[tuple[str, int]],
) -> Iterator[tuple[str, list[int]]]:
    """Agrupa todos os valores de cada chave (simulação do shuffle do Hadoop)."""
    pairs_sorted = sorted(pairs, key=operator.itemgetter(0))
    for key, group in itertools.groupby(pairs_sorted, key=operator.itemgetter(0)):
        yield key, [v for _, v in group]


def reducer(key: str, values: list[int]) -> tuple[str, int]:
    """Reduz a lista de 1s à contagem total."""
    return key, sum(values)


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------

def wordcount(input_path: Path) -> list[tuple[str, int]]:
    """Executa map → shuffle → reduce e retorna lista (word, count) ordenada."""
    lines = input_path.read_text(encoding="utf-8").splitlines()

    # Map
    mapped: list[tuple[str, int]] = []
    for line in lines:
        mapped.extend(mapper(line))

    # Shuffle & Sort
    grouped = shuffle_and_sort(mapped)

    # Reduce
    counts: list[tuple[str, int]] = [reducer(k, vs) for k, vs in grouped]

    # Ordenação final: count desc, word asc em empate
    counts.sort(key=lambda x: (-x[1], x[0]))
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="wordcount MapReduce")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    results = wordcount(input_path)

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["word", "count"])
        writer.writerows(results)


if __name__ == "__main__":
    main()
