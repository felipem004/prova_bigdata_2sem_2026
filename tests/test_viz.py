"""Testes do estágio viz."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from viz import build_dashboard


def _escreve_top(path: Path, rows: list[tuple[str, float, int]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["category", "revenue", "rank"])
        for cat, rev, rank in rows:
            writer.writerow([cat, f"{rev:.2f}", rank])


def test_pct_share_soma_100(tmp_path: Path) -> None:
    arq = tmp_path / "top.csv"
    _escreve_top(arq, [("a", 50.0, 1), ("b", 30.0, 2), ("c", 20.0, 3)])
    rows = build_dashboard(arq)
    total = sum(r[3] for r in rows)
    assert abs(total - 100.0) < 0.1  # tolerância de arredondamento


def test_pct_share_calculo(tmp_path: Path) -> None:
    arq = tmp_path / "top.csv"
    _escreve_top(arq, [("a", 200.0, 1), ("b", 200.0, 2)])
    rows = build_dashboard(arq)
    # Cada categoria tem 50%
    for _, _, _, pct in rows:
        assert abs(pct - 50.0) < 0.01


def test_ordenacao_por_rank(tmp_path: Path) -> None:
    arq = tmp_path / "top.csv"
    _escreve_top(arq, [("b", 50.0, 2), ("a", 100.0, 1)])
    rows = build_dashboard(arq)
    assert rows[0][2] == 1
    assert rows[1][2] == 2


def test_amostra_real(tmp_path: Path) -> None:
    """Verifica pct_share com dados da amostra seed 42."""
    arq = tmp_path / "top.csv"
    _escreve_top(arq, [
        ("livros",      885.52, 1),
        ("eletronicos", 679.58, 2),
        ("moda",        251.16, 3),
    ])
    rows = build_dashboard(arq)
    total_rev = 885.52 + 679.58 + 251.16

    expected_pct = [r / total_rev * 100 for r in [885.52, 679.58, 251.16]]
    for i, (_, _, _, pct) in enumerate(rows):
        assert abs(pct - expected_pct[i]) < 0.01
