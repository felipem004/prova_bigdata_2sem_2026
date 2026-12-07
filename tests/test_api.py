"""Testes da API HTTP (estágio api).

Sobe o servidor em thread separada numa porta efêmera e verifica
todos os endpoints, códigos de status e formatos de resposta.
"""

import csv
import json
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from api import DataStore, make_handler


# ---------------------------------------------------------------------------
# Fixture: cria arquivos mínimos e sobe o servidor em thread
# ---------------------------------------------------------------------------

REVENUE_ROWS = [
    ("eletronicos", 679.58),
    ("livros",      885.52),
    ("moda",        251.16),
]
TOP_ROWS = [
    ("livros",      885.52, 1),
    ("eletronicos", 679.58, 2),
    ("moda",        251.16, 3),
]
DASHBOARD_ROWS = [
    ("livros",      885.52, 1, 48.76),
    ("eletronicos", 679.58, 2, 37.42),
    ("moda",        251.16, 3, 13.83),
]
SUMMARY = {
    "event_counts":           {"add_to_cart": 14, "purchase": 6, "view": 40},
    "products_por_categoria": {"eletronicos": 4, "livros": 3, "moda": 3},
    "usuarios_com_receita":   6,
    "categorias_ranqueadas":  ["livros", "eletronicos", "moda"],
    "top_category":           "livros",
    "ml_accuracy":            0.9444,
    "sentiment_counts":       {"neg": 10, "neu": 3, "pos": 2},
}


def _cria_input(tmp_path: Path) -> Path:
    d = tmp_path / "api_input"
    d.mkdir()

    with (d / "revenue_by_category.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["category", "revenue"])
        for cat, rev in REVENUE_ROWS:
            w.writerow([cat, f"{rev:.2f}"])

    with (d / "top_categories.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["category", "revenue", "rank"])
        for cat, rev, rank in TOP_ROWS:
            w.writerow([cat, f"{rev:.2f}", rank])

    with (d / "dashboard_dataset.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["category", "revenue", "rank", "pct_share"])
        for cat, rev, rank, pct in DASHBOARD_ROWS:
            w.writerow([cat, f"{rev:.2f}", rank, f"{pct:.2f}"])

    with (d / "pipeline_summary.json").open("w", encoding="utf-8") as fh:
        json.dump(SUMMARY, fh)

    return d


def _get(url: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


class _Servidor:
    def __init__(self, input_dir: Path) -> None:
        store   = DataStore(input_dir)
        handler = make_handler(store)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port   = self.server.server_address[1]
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        # Aguarda o servidor responder
        for _ in range(20):
            try:
                _get(f"http://127.0.0.1:{self.port}/health")
                break
            except Exception:
                time.sleep(0.05)

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def stop(self) -> None:
        self.server.shutdown()


# ---------------------------------------------------------------------------
# Testes
# ---------------------------------------------------------------------------

def test_health(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/health"))
    srv.stop()
    assert status == 200
    assert body == {"status": "ok"}


def test_receita_por_categoria_lista(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/receita-por-categoria"))
    srv.stop()
    assert status == 200
    assert isinstance(body, list)
    categorias = [r["category"] for r in body]
    assert categorias == sorted(categorias)


def test_receita_por_categoria_formato(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    _, body = _get(srv.url("/receita-por-categoria"))
    srv.stop()
    for item in body:
        # revenue deve ser string com 2 casas decimais
        assert "." in item["revenue"]
        assert len(item["revenue"].split(".")[1]) == 2


def test_receita_por_categoria_individual(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/receita-por-categoria/livros"))
    srv.stop()
    assert status == 200
    assert body["category"] == "livros"
    assert body["revenue"] == "885.52"


def test_receita_categoria_inexistente(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/receita-por-categoria/inexistente"))
    srv.stop()
    assert status == 404
    assert "erro" in body


def test_top_categorias(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/top-categorias"))
    srv.stop()
    assert status == 200
    assert isinstance(body, list)
    ranks = [r["rank"] for r in body]
    assert ranks == sorted(ranks)
    # rank deve ser inteiro
    assert all(isinstance(r, int) for r in ranks)


def test_resumo(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/resumo"))
    srv.stop()
    assert status == 200
    assert "event_counts" in body
    assert "ml_accuracy" in body
    assert "sentiment_counts" in body


def test_caminho_inexistente_404(tmp_path: Path) -> None:
    srv = _Servidor(_cria_input(tmp_path))
    status, body = _get(srv.url("/nao-existe"))
    srv.stop()
    assert status == 404
    assert "erro" in body


def test_metodo_nao_permitido_405(tmp_path: Path) -> None:
    import urllib.request
    srv = _Servidor(_cria_input(tmp_path))
    req = urllib.request.Request(srv.url("/health"), data=b"{}", method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            status = r.status
            body = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        status = e.code
        body = json.loads(e.read().decode())
    srv.stop()
    assert status == 405
    assert "erro" in body
