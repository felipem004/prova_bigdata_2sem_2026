"""Testes do estágio wordcount."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from wordcount import mapper, shuffle_and_sort, reducer, wordcount


def test_mapper_emite_pares() -> None:
    pares = list(mapper("mega tenis acme"))
    assert pares == [("mega", 1), ("tenis", 1), ("acme", 1)]


def test_mapper_linha_vazia() -> None:
    assert list(mapper("")) == []


def test_shuffle_agrupa_mesma_chave() -> None:
    pares = [("a", 1), ("b", 1), ("a", 1)]
    grupos = dict(shuffle_and_sort(pares))
    assert grupos["a"] == [1, 1]
    assert grupos["b"] == [1]


def test_reducer_soma() -> None:
    assert reducer("palavra", [1, 1, 1]) == ("palavra", 3)


def test_wordcount_ordenacao(tmp_path: Path) -> None:
    titles = tmp_path / "titles.txt"
    titles.write_text("a b c\na b\na\n", encoding="utf-8")
    result = wordcount(titles)
    assert result[0] == ("a", 3)
    assert result[1] == ("b", 2)
    assert result[2] == ("c", 1)


def test_wordcount_empate_alfabetico(tmp_path: Path) -> None:
    """Em empate de count, a ordem deve ser alphabética crescente."""
    titles = tmp_path / "titles.txt"
    titles.write_text("z y\n", encoding="utf-8")
    result = wordcount(titles)
    assert result[0][0] == "y"
    assert result[1][0] == "z"


def test_wordcount_cabecalho_csv(tmp_path: Path) -> None:
    """run.sh grava CSV com cabeçalho word,count."""
    import csv
    from wordcount import wordcount as wc

    titles = tmp_path / "t.txt"
    titles.write_text("foo bar foo\n", encoding="utf-8")
    out = tmp_path / "out.csv"

    # Chama main via argparse simulado
    import sys as _sys
    _sys.argv = ["wordcount.py", "--input", str(titles), "--output", str(out)]
    from wordcount import main
    main()

    with out.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    assert rows[0]["word"] == "foo"
    assert rows[0]["count"] == "2"


def test_wordcount_amostra_real() -> None:
    """Verifica resultado na amostra real (seed 42)."""
    titles = Path(__file__).parent.parent / "data/amostra/titles.txt"
    result = wordcount(titles)
    counts = [c for _, c in result]

    # As duas mais frequentes têm count 4
    assert result[0][1] == 4
    assert result[1][1] == 4
    # As primeiras devem ser premium e umbrella (empate, ordem alfabética)
    assert result[0][0] == "premium"
    assert result[1][0] == "umbrella"

    # Count decrescente
    for i in range(len(counts) - 1):
        assert counts[i] >= counts[i + 1]
