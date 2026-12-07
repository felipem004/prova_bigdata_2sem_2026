"""Testes do estágio nosql — incluindo a propriedade de round-trip."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nosql import parse, print_catalog, count_by_category, FIELD_ORDER


PRODUTOS_FIXTURE = [
    {"product_id": "2000", "category": "eletronicos", "brand": "acme",
     "price": "373.36", "title": "mega tenis acme"},
    {"product_id": "2001", "category": "livros",      "brand": "acme",
     "price": "341.58", "title": "premium livro acme"},
    {"product_id": "2002", "category": "eletronicos", "brand": "globex",
     "price": "25.57",  "title": "super tenis globex"},
]


def test_parse_normaliza_tipos() -> None:
    fonte = json.dumps(PRODUTOS_FIXTURE)
    catalog = parse(fonte)
    assert isinstance(catalog[0]["product_id"], int)
    assert isinstance(catalog[0]["price"], float)
    assert isinstance(catalog[0]["category"], str)


def test_parse_ordem_de_campos() -> None:
    fonte = json.dumps(PRODUTOS_FIXTURE)
    catalog = parse(fonte)
    for produto in catalog:
        assert list(produto.keys()) == FIELD_ORDER


def test_round_trip() -> None:
    """parse(print_catalog(parse(x))) == parse(x)"""
    fonte = json.dumps(PRODUTOS_FIXTURE)
    primeira_passagem  = parse(fonte)
    segunda_passagem   = parse(print_catalog(primeira_passagem))
    assert primeira_passagem == segunda_passagem


def test_round_trip_tipos_preservados() -> None:
    """O round-trip não deve alterar tipos normalizados."""
    fonte = json.dumps(PRODUTOS_FIXTURE)
    catalog = parse(fonte)
    catalog2 = parse(print_catalog(catalog))
    for p1, p2 in zip(catalog, catalog2):
        assert type(p1["product_id"]) is type(p2["product_id"])
        assert type(p1["price"]) is type(p2["price"])


def test_count_by_category() -> None:
    fonte = json.dumps(PRODUTOS_FIXTURE)
    catalog = parse(fonte)
    counts = count_by_category(catalog)
    assert counts["eletronicos"] == 2
    assert counts["livros"] == 1


def test_count_by_category_chaves_ordenadas() -> None:
    fonte = json.dumps(PRODUTOS_FIXTURE)
    catalog = parse(fonte)
    counts = count_by_category(catalog)
    assert list(counts.keys()) == sorted(counts.keys())


def test_amostra_real() -> None:
    arq = Path(__file__).parent.parent / "data/amostra/products.json"
    fonte = arq.read_text(encoding="utf-8")
    catalog = parse(fonte)
    counts = count_by_category(catalog)
    assert counts == {"eletronicos": 4, "livros": 3, "moda": 3}
