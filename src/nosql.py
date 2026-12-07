"""
Estágio nosql — modelo de dados NoSQL e consulta de agregação.

Modelo escolhido: documento (document store), onde cada produto é um documento
com campos normalizados. A coleção é mantida em memória como lista de dicts —
mesma estrutura que MongoDB ou DynamoDB usariam. A contagem por categoria é
feita como uma agregação sobre a coleção, equivalente ao pipeline
$group do MongoDB.

Round-trip:
  parse  → lê o JSON/lista e normaliza tipos
  print  → serializa de volta para JSON com chaves ordenadas
  parse(print(parse(x))) == parse(x)  ← invariante garantida por testes

Saída: catalog_query.json — objeto {categoria: quantidade}, chaves ordenadas.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Tipos
# ---------------------------------------------------------------------------

Product = dict[str, Any]
Catalog = list[Product]


# ---------------------------------------------------------------------------
# Parser e Printer (round-trip)
# ---------------------------------------------------------------------------

FIELD_ORDER = ["product_id", "category", "brand", "price", "title"]


def _normalize_product(raw: dict) -> Product:
    """Normaliza um produto: product_id → int, price → float, campos reordenados."""
    return {
        "product_id": int(raw["product_id"]),
        "category":   str(raw["category"]),
        "brand":      str(raw["brand"]),
        "price":      float(raw["price"]),
        "title":      str(raw["title"]),
    }


def parse(source: str) -> Catalog:
    """
    Faz o parse de um JSON (array de produtos) e normaliza cada documento.
    Propriedade: parse(print_catalog(parse(x))) == parse(x)
    """
    raw_list = json.loads(source)
    return [_normalize_product(p) for p in raw_list]


def print_catalog(catalog: Catalog) -> str:
    """
    Serializa o catálogo para JSON com chaves ordenadas conforme FIELD_ORDER.
    Usado no round-trip; não é a saída final do estágio.
    """
    # Garante a ordem de campos definida
    ordered = [
        {field: product[field] for field in FIELD_ORDER}
        for product in catalog
    ]
    return json.dumps(ordered, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Consulta / agregação NoSQL
# ---------------------------------------------------------------------------

def count_by_category(catalog: Catalog) -> dict[str, int]:
    """
    Agrega a coleção por categoria — equivalente ao $group do MongoDB.
    Retorna {categoria: quantidade}, chaves ordenadas.
    """
    acc: dict[str, int] = defaultdict(int)
    for product in catalog:
        acc[product["category"]] += 1
    return dict(sorted(acc.items()))


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="nosql catalog query")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    source  = input_path.read_text(encoding="utf-8")
    catalog = parse(source)
    result  = count_by_category(catalog)

    with output_path.open("w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, sort_keys=True)


if __name__ == "__main__":
    main()
