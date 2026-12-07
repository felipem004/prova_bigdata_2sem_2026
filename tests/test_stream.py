"""Testes do estágio stream."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from stream import event_stream, process_stream


def _escreve_eventos(path: Path, eventos: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for ev in eventos:
            fh.write(json.dumps(ev) + "\n")


def test_event_stream_entrega_um_por_vez(tmp_path: Path) -> None:
    """O gerador deve entregar exatamente um evento por chamada."""
    eventos = [
        {"event_id": "e0", "event_type": "view",    "user_id": 1, "price": 10.0},
        {"event_id": "e1", "event_type": "purchase", "user_id": 2, "price": 20.0},
    ]
    arq = tmp_path / "events.jsonl"
    _escreve_eventos(arq, eventos)

    stream = list(event_stream(arq))
    assert len(stream) == 2
    assert stream[0]["event_id"] == "e0"
    assert stream[1]["event_id"] == "e1"


def test_process_stream_contagem(tmp_path: Path) -> None:
    eventos = [
        {"event_type": "view"},
        {"event_type": "view"},
        {"event_type": "purchase"},
        {"event_type": "add_to_cart"},
        {"event_type": "view"},
    ]
    arq = tmp_path / "events.jsonl"
    _escreve_eventos(arq, eventos)

    counts = process_stream(arq)
    assert counts["view"] == 3
    assert counts["purchase"] == 1
    assert counts["add_to_cart"] == 1


def test_process_stream_amostra_real() -> None:
    """Verifica contagens na amostra seed 42."""
    arq = Path(__file__).parent.parent / "data/amostra/events.jsonl"
    counts = process_stream(arq)
    assert counts["view"] == 40
    assert counts["purchase"] == 6
    assert counts["add_to_cart"] == 14


def test_saida_csv_ordenada(tmp_path: Path) -> None:
    """CSV de saída deve ter event_type em ordem crescente."""
    import csv
    eventos = [
        {"event_type": "view"},
        {"event_type": "add_to_cart"},
        {"event_type": "purchase"},
    ]
    arq = tmp_path / "events.jsonl"
    _escreve_eventos(arq, eventos)
    out = tmp_path / "out.csv"

    import sys as _sys
    _sys.argv = ["stream.py", "--input", str(arq), "--output", str(out)]
    from stream import main
    main()

    with out.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    tipos = [r["event_type"] for r in rows]
    assert tipos == sorted(tipos)
