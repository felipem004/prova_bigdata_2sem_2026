"""Testes do estágio dw."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dw import rank_categories, TOP_N


def _escreve_revenue(path: Path, rows: list[tuple[str, float]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["category", "revenue"])
        for cat, rev in rows:
            writer.writerow([cat, f"{rev:.2f}"])


def test_rank_comeca_em_1(tmp_path: Path) -> None:
    arq = tmp_path / "rev.csv"
    _escreve_revenue(arq, [("a", 100.0), ("b", 50.0)])
    result = rank_categories(arq)
    assert result[0][2] == 1
    assert result[1][2] == 2


def test_top_5_maximo(tmp_path: Path) -> None:
    arq = tmp_path / "rev.csv"
    dados = [(f"cat{i}", float(100 - i)) for i in range(10)]
    _escreve_revenue(arq, dados)
    result = rank_categories(arq)
    assert len(result) == TOP_N == 5


def test_menos_de_5_retorna_todas(tmp_path: Path) -> None:
    arq = tmp_path / "rev.csv"
    _escreve_revenue(arq, [("a", 10.0), ("b", 20.0)])
    result = rank_categories(arq)
    assert len(result) == 2


def test_ordenacao_revenue_desc(tmp_path: Path) -> None:
    arq = tmp_path / "rev.csv"
    _escreve_revenue(arq, [("b", 50.0), ("a", 100.0), ("c", 30.0)])
    result = rank_categories(arq)
    revenues = [r for _, r, _ in result]
    assert revenues == sorted(revenues, reverse=True)


def test_empate_category_asc(tmp_path: Path) -> None:
    """Em empate de revenue, a ordem de category deve ser crescente."""
    arq = tmp_path / "rev.csv"
    _escreve_revenue(arq, [("zeta", 100.0), ("alfa", 100.0)])
    result = rank_categories(arq)
    assert result[0][0] == "alfa"
    assert result[1][0] == "zeta"


def test_amostra_real(tmp_path: Path) -> None:
    """Verifica resultado com os dados de revenue da amostra seed 42."""
    arq = tmp_path / "rev.csv"
    _escreve_revenue(arq, [
        ("eletronicos", 679.58),
        ("livros",      885.52),
        ("moda",        251.16),
    ])
    result = rank_categories(arq)
    assert result[0] == ("livros",      885.52, 1)
    assert result[1] == ("eletronicos", 679.58, 2)
    assert result[2] == ("moda",        251.16, 3)
