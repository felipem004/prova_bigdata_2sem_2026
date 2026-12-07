"""
Estágio nlp — análise de sentimento por léxico.

Para cada review em reviews.jsonl:
  - tokens: quantidade de palavras separadas por espaço em branco
  - sentiment: compara tokens contra léxicos positivo e negativo

Léxico positivo: excelente adorei recomendo otima rapida satisfeito perfeito
                 funcionou bem gostei muito bastante super qualidade
Léxico negativo: pessimo quebrou nao ruim defeito horrivel decepcionado
                 fraco perda

Regra:
  positivos > negativos → pos
  negativos > positivos → neg
  empate (inclusive 0x0) → neu

Saída: sentiment.csv — cabeçalho review_id,tokens,sentiment
Ordenação: review_id crescente.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


POSITIVE_TOKENS = {
    "excelente", "adorei", "recomendo", "otima", "rapida",
    "satisfeito", "perfeito", "funcionou", "bem", "gostei",
    "muito", "bastante", "super", "qualidade",
}

NEGATIVE_TOKENS = {
    "pessimo", "quebrou", "nao", "ruim", "defeito",
    "horrivel", "decepcionado", "fraco", "perda",
}


def classify_sentiment(text: str) -> tuple[int, str]:
    """
    Tokeniza o texto por espaço em branco e classifica o sentimento.
    Retorna (quantidade_de_tokens, sentiment).
    """
    words = text.split()
    token_count = len(words)

    pos_count = sum(1 for w in words if w in POSITIVE_TOKENS)
    neg_count = sum(1 for w in words if w in NEGATIVE_TOKENS)

    if pos_count > neg_count:
        sentiment = "pos"
    elif neg_count > pos_count:
        sentiment = "neg"
    else:
        sentiment = "neu"

    return token_count, sentiment


def process_reviews(input_path: Path) -> list[tuple[str, int, str]]:
    """
    Lê reviews.jsonl e retorna lista de (review_id, tokens, sentiment)
    ordenada por review_id crescente.
    """
    results: list[tuple[str, int, str]] = []

    with input_path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            review = json.loads(line)
            tokens, sentiment = classify_sentiment(review["text"])
            results.append((review["review_id"], tokens, sentiment))

    results.sort(key=lambda x: x[0])
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="nlp sentiment analysis")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = process_reviews(Path(args.input))

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["review_id", "tokens", "sentiment"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
