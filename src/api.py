"""
Estágio api — serviço HTTP REST local.

Sobe um servidor HTTP em 0.0.0.0:<port> (padrão 8000) lendo os arquivos
de saída dos estágios anteriores na inicialização.

Arquivos esperados no --input:
  revenue_by_category.csv
  top_categories.csv
  dashboard_dataset.csv
  pipeline_summary.json

Endpoints:
  GET /health
  GET /receita-por-categoria
  GET /receita-por-categoria/{categoria}
  GET /top-categorias
  GET /resumo

Implementado com http.server da stdlib (sem dependências externas),
atendendo requisições concorrentes via ThreadingHTTPServer.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote


# ---------------------------------------------------------------------------
# Carregamento dos dados na inicialização
# ---------------------------------------------------------------------------

class DataStore:
    def __init__(self, input_dir: Path) -> None:
        self.revenue_by_category: list[dict] = self._load_revenue(
            input_dir / "revenue_by_category.csv"
        )
        self.top_categories: list[dict] = self._load_top(
            input_dir / "top_categories.csv"
        )
        self.dashboard: list[dict] = self._load_dashboard(
            input_dir / "dashboard_dataset.csv"
        )
        self.summary: dict = self._load_summary(
            input_dir / "pipeline_summary.json"
        )
        # Índice rápido para lookup por categoria
        self._category_index: dict[str, dict] = {
            r["category"]: r for r in self.revenue_by_category
        }

    @staticmethod
    def _load_revenue(path: Path) -> list[dict]:
        rows = []
        with path.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                rows.append({
                    "category": row["category"],
                    "revenue":  f"{float(row['revenue']):.2f}",
                })
        rows.sort(key=lambda x: x["category"])
        return rows

    @staticmethod
    def _load_top(path: Path) -> list[dict]:
        rows = []
        with path.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                rows.append({
                    "category": row["category"],
                    "revenue":  f"{float(row['revenue']):.2f}",
                    "rank":     int(row["rank"]),
                })
        rows.sort(key=lambda x: x["rank"])
        return rows

    @staticmethod
    def _load_dashboard(path: Path) -> list[dict]:
        rows = []
        with path.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                rows.append({
                    "category":  row["category"],
                    "revenue":   f"{float(row['revenue']):.2f}",
                    "rank":      int(row["rank"]),
                    "pct_share": f"{float(row['pct_share']):.2f}",
                })
        rows.sort(key=lambda x: x["rank"])
        return rows

    @staticmethod
    def _load_summary(path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Handler HTTP
# ---------------------------------------------------------------------------

def _json_response(handler: BaseHTTPRequestHandler, status: int, data) -> None:
    body = json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def make_handler(store: DataStore):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            # Suprime log de acesso no terminal para limpeza
            pass

        def do_GET(self):
            path = unquote(self.path.rstrip("/"))

            if path == "/health":
                _json_response(self, 200, {"status": "ok"})

            elif path == "/receita-por-categoria":
                _json_response(self, 200, store.revenue_by_category)

            elif path.startswith("/receita-por-categoria/"):
                categoria = path[len("/receita-por-categoria/"):]
                item = store._category_index.get(categoria)
                if item is None:
                    _json_response(self, 404, {"erro": f"Categoria '{categoria}' não encontrada."})
                else:
                    _json_response(self, 200, item)

            elif path == "/top-categorias":
                _json_response(self, 200, store.dashboard)

            elif path == "/resumo":
                _json_response(self, 200, store.summary)

            else:
                _json_response(self, 404, {"erro": f"Caminho '{path}' não encontrado."})

        def do_POST(self):
            _json_response(self, 405, {"erro": "Método não permitido."})

        def do_PUT(self):
            _json_response(self, 405, {"erro": "Método não permitido."})

        def do_DELETE(self):
            _json_response(self, 405, {"erro": "Método não permitido."})

        def do_PATCH(self):
            _json_response(self, 405, {"erro": "Método não permitido."})

    return Handler


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="api HTTP local")
    parser.add_argument("--input", required=True)
    parser.add_argument("--port",  type=int, default=8000)
    args = parser.parse_args()

    input_dir = Path(args.input)
    store     = DataStore(input_dir)
    handler   = make_handler(store)

    server = ThreadingHTTPServer(("0.0.0.0", args.port), handler)
    print(f"API rodando em http://0.0.0.0:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.", flush=True)


if __name__ == "__main__":
    main()
