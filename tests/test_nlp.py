"""Testes do estágio nlp."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nlp import classify_sentiment, process_reviews, POSITIVE_TOKENS, NEGATIVE_TOKENS


def test_sentimento_positivo() -> None:
    tokens, sent = classify_sentiment("excelente qualidade adorei recomendo")
    assert sent == "pos"
    assert tokens == 4


def test_sentimento_negativo() -> None:
    tokens, sent = classify_sentiment("pessimo produto horrivel defeito")
    assert sent == "neg"
    assert tokens == 4


def test_sentimento_neutro_zero_zero() -> None:
    """Texto sem palavras do léxico → 0 × 0 → neu."""
    tokens, sent = classify_sentiment("razoavel cumpre o basico")
    assert sent == "neu"


def test_sentimento_empate() -> None:
    """Mesmo número de pos e neg → neu."""
    tokens, sent = classify_sentiment("excelente pessimo")
    assert sent == "neu"


def test_token_count() -> None:
    tokens, _ = classify_sentiment("a b c d e")
    assert tokens == 5


def test_lexicos_sem_interseccao() -> None:
    """Léxicos positivo e negativo não devem ter palavras em comum."""
    assert POSITIVE_TOKENS.isdisjoint(NEGATIVE_TOKENS)


def test_process_reviews_ordenacao(tmp_path: Path) -> None:
    import json
    arq = tmp_path / "reviews.jsonl"
    with arq.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({"review_id": "rev-002", "product_id": 1, "rating": 5,
                              "text": "excelente"}) + "\n")
        fh.write(json.dumps({"review_id": "rev-001", "product_id": 2, "rating": 1,
                              "text": "pessimo"}) + "\n")
    rows = process_reviews(arq)
    assert rows[0][0] == "rev-001"
    assert rows[1][0] == "rev-002"


def test_amostra_real_counts() -> None:
    arq = Path(__file__).parent.parent / "data/amostra/reviews.jsonl"
    rows = process_reviews(arq)
    counts = {"neg": 0, "neu": 0, "pos": 0}
    for _, _, sent in rows:
        counts[sent] += 1
    # Total deve bater com o número de reviews
    assert sum(counts.values()) == len(rows) == 15
    # As três chaves devem existir sempre
    assert set(counts.keys()) == {"neg", "neu", "pos"}


def test_amostra_real_valores() -> None:
    """Verifica contagens exatas na amostra seed 42."""
    arq = Path(__file__).parent.parent / "data/amostra/reviews.jsonl"
    rows = process_reviews(arq)
    counts = {"neg": 0, "neu": 0, "pos": 0}
    for _, _, sent in rows:
        counts[sent] += 1
    assert counts["neg"] == 10
    assert counts["neu"] == 3
    assert counts["pos"] == 2
