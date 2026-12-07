"""Testes do estágio ml."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ml import train_and_evaluate, FEATURES, LABEL


def test_retorna_float() -> None:
    arq = Path(__file__).parent.parent / "data/amostra/features.parquet"
    acc = train_and_evaluate(arq)
    assert isinstance(acc, float)


def test_acuracia_entre_zero_e_um() -> None:
    arq = Path(__file__).parent.parent / "data/amostra/features.parquet"
    acc = train_and_evaluate(arq)
    assert 0.0 <= acc <= 1.0


def test_acuracia_arredondada_4_casas() -> None:
    arq = Path(__file__).parent.parent / "data/amostra/features.parquet"
    acc = train_and_evaluate(arq)
    # round(x, 4) → no máximo 4 casas decimais
    assert round(acc, 4) == acc


def test_determinismo() -> None:
    """Duas execuções devem produzir exatamente o mesmo valor (random_state fixo)."""
    arq = Path(__file__).parent.parent / "data/amostra/features.parquet"
    assert train_and_evaluate(arq) == train_and_evaluate(arq)


def test_features_corretas() -> None:
    assert FEATURES == ["price", "price_ratio", "user_bucket"]
    assert LABEL == "converteu"


def test_acuracia_amostra_seed42() -> None:
    """Valor esperado para a amostra seed 42 com as configurações fixadas."""
    arq = Path(__file__).parent.parent / "data/amostra/features.parquet"
    acc = train_and_evaluate(arq)
    assert acc == 0.9444
