"""
Estágio stream — processamento como fluxo (tema Kafka/Spark Streaming).

Os eventos de events.jsonl são consumidos linha a linha como um fluxo
contínuo: cada linha representa uma mensagem de um tópico Kafka.
A contagem é acumulada em um estado em memória que seria, num pipeline
real, o estado mantido pelo Spark Structured Streaming (ou Flink).

Requisito de competência: eventos consumidos como fluxo, não como lote.
A implementação usa um gerador Python que entrega uma mensagem de cada vez,
mimetizando o consumer de um tópico Kafka sem dependência de broker externo
(o container não tem rede). Em docs/DECISOES.md está a justificativa da escolha.

Saída: event_counts.csv — cabeçalho event_type,count
Ordenação: event_type crescente.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from typing import Generator
import json


# ---------------------------------------------------------------------------
# Simulação do fluxo (stream consumer)
# ---------------------------------------------------------------------------

def event_stream(input_path: Path) -> Generator[dict, None, None]:
    """
    Gera um evento por vez a partir do arquivo, simulando a leitura
    contínua de um tópico Kafka mensagem a mensagem.
    """
    with input_path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def process_stream(input_path: Path) -> dict[str, int]:
    """
    Processa o fluxo de eventos e mantém a contagem acumulada por event_type,
    equivalente ao estado de uma janela unbounded do Structured Streaming.
    """
    state: dict[str, int] = defaultdict(int)

    for event in event_stream(input_path):
        event_type = event["event_type"]
        # Atualização incremental do estado — coração do processamento de stream
        state[event_type] += 1

    return dict(state)


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="stream event counter")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    counts = process_stream(input_path)

    # Ordena por event_type crescente
    rows = sorted(counts.items(), key=lambda x: x[0])

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["event_type", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
