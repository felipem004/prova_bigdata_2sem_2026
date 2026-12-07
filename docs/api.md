# API de Consulta — MercadoFacil

## Como subir

```bash
# A partir do repositório (host ou container):
./run.sh api --input <diretório_com_saídas> [--port 8000]
```

O `--input` deve ser um diretório contendo:
- `revenue_by_category.csv`
- `top_categories.csv`
- `dashboard_dataset.csv`
- `pipeline_summary.json`

A API lê os arquivos na inicialização e fica pronta em até 2 segundos.
Responde em `/health` quando estiver pronta.

**Dentro do container:**

```bash
docker run --rm -p 8000:8000 \
  -v /caminho/para/saidas:/saidas:ro \
  --entrypoint /bin/bash \
  mercadofacil-prova \
  -c "echo '127.0.0.1 $(hostname)' >> /etc/hosts && ./run.sh api --input /saidas --port 8000"
```

---

## Endpoints

Todas as respostas são `application/json; charset=utf-8` com chaves ordenadas.

### `GET /health`

Verifica se o serviço está no ar.

**Resposta 200:**
```json
{"status": "ok"}
```

---

### `GET /receita-por-categoria`

Lista a receita de todas as categorias, ordenada por `category` crescente.

**Resposta 200:**
```json
[
  {"category": "eletronicos", "revenue": "679.58"},
  {"category": "livros",      "revenue": "885.52"},
  {"category": "moda",        "revenue": "251.16"}
]
```

`revenue` é uma string com exatamente 2 casas decimais.

---

### `GET /receita-por-categoria/{categoria}`

Retorna a receita de uma categoria específica.

**Resposta 200:**
```bash
GET /receita-por-categoria/livros
```
```json
{"category": "livros", "revenue": "885.52"}
```

**Resposta 404 — categoria não encontrada:**
```bash
GET /receita-por-categoria/nao-existe
```
```json
{"erro": "Categoria 'nao-existe' não encontrada."}
```

---

### `GET /top-categorias`

Retorna o conteúdo de `dashboard_dataset.csv`: top categorias com rank e participação percentual.
Ordenado por `rank` crescente.

**Resposta 200:**
```json
[
  {"category": "livros",      "pct_share": "48.76", "rank": 1, "revenue": "885.52"},
  {"category": "eletronicos", "pct_share": "37.42", "rank": 2, "revenue": "679.58"},
  {"category": "moda",        "pct_share": "13.83", "rank": 3, "revenue": "251.16"}
]
```

`rank` é inteiro; `revenue` e `pct_share` são strings com 2 casas decimais.

---

### `GET /resumo`

Retorna o conteúdo completo de `pipeline_summary.json`.

**Resposta 200:**
```json
{
  "categorias_ranqueadas": ["livros", "eletronicos", "moda"],
  "event_counts": {"add_to_cart": 14, "purchase": 6, "view": 40},
  "ml_accuracy": 0.9444,
  "products_por_categoria": {"eletronicos": 4, "livros": 3, "moda": 3},
  "sentiment_counts": {"neg": 10, "neu": 3, "pos": 2},
  "top_category": "livros",
  "usuarios_com_receita": 6
}
```

---

## Erros

| Situação | Status | Corpo |
|---|---|---|
| Caminho não mapeado | `404` | `{"erro": "Caminho '<path>' não encontrado."}` |
| Método não permitido (POST, PUT, etc.) | `405` | `{"erro": "Método não permitido."}` |
| Categoria não encontrada | `404` | `{"erro": "Categoria '<cat>' não encontrada."}` |

---

## Exemplos de chamada

```bash
# Verificar saúde
curl http://localhost:8000/health

# Listar receita por categoria
curl http://localhost:8000/receita-por-categoria

# Buscar categoria específica
curl http://localhost:8000/receita-por-categoria/livros

# Top categorias com pct_share
curl http://localhost:8000/top-categorias

# Resumo do pipeline
curl http://localhost:8000/resumo

# Erro: categoria inexistente
curl -i http://localhost:8000/receita-por-categoria/inexistente
# HTTP/1.0 404
# {"erro": "Categoria 'inexistente' não encontrada."}

# Erro: método não permitido
curl -i -X POST http://localhost:8000/health
# HTTP/1.0 405
# {"erro": "Método não permitido."}
```

---

## Decisão de implementação

Implementado com `http.server.ThreadingHTTPServer` da stdlib do Python (sem dependências
externas). O `ThreadingHTTPServer` abre uma thread por requisição, atendendo clientes
concorrentes. A escolha está justificada em `docs/DECISOES.md` (seção `api`).
