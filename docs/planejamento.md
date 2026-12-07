# Planejamento do Projeto — MercadoFacil

## 1. Problema de negócio

A MercadoFacil registra cada interação de usuário com seu catálogo (views, carrinhos e
compras), mantém um catálogo de produtos e coleta reviews. O problema é transformar esse
volume de dados brutos em informação utilizável: quais categorias geram mais receita,
quais produtos recebem feedback negativo, e se é possível prever quais eventos vão
resultar em compra. Sem um pipeline estruturado, cada pergunta de negócio exige um
script ad-hoc diferente, sem reprodutibilidade nem escala.

---

## 2. Objetivos (mensuráveis)

| Objetivo | Como medir |
|---|---|
| Implementar 11 estágios executáveis via `run.sh` | Todos retornam exit code 0 com saída no formato correto |
| Acurácia do modelo de ML ≥ 90% na amostra | `ml_metrics.json` com `accuracy ≥ 0.9` |
| Pipeline integrado executa em < 5 minutos na amostra | Tempo medido com `time ./run.sh pipeline ...` |
| Infraestrutura AWS reproduzível em < 30 min | Comandos documentados em `nuvem.md` |
| Todos os 53 testes unitários passam | `pytest tests/ -v` retorna 0 |

---

## 3. Dados e fontes

| Arquivo | Formato | Uso |
|---|---|---|
| `events.jsonl` / `.parquet` | JSONL / Parquet | Estágios stream, rdd, sql, pipeline |
| `products.json` / `.parquet` | JSON / Parquet | Estágios nosql, sql |
| `reviews.jsonl` | JSONL | Estágio nlp |
| `titles.txt` | Texto | Estágio wordcount |
| `features.parquet` | Parquet | Estágio ml |

Todos os dados são gerados deterministicamente por `gerar_dados.py --seed 42`.

---

## 4. Ferramentas de Big Data e justificativas

| Ferramenta | Estágio | Por quê |
|---|---|---|
| Python puro (map/shuffle/reduce) | wordcount | Demonstrar o paradigma MapReduce sem dependência extra; a amostra cabe em memória |
| Gerador Python (stream consumer) | stream | Simular o consumo de um tópico Kafka mensagem a mensagem sem broker externo; o container não tem rede |
| Dict Python (document store) | nosql | Modelar o catálogo como coleção de documentos (MongoDB-like) sem dependência de servidor NoSQL; foco na estrutura do modelo |
| PySpark RDD | rdd | API de mais baixo nível do Spark; explicita transformações distribuídas (map, filter, reduceByKey) |
| PySpark SQL + DataFrame | sql | API estruturada com SQL; pushdown de predicados no Parquet; mais legível para engenheiros de dados |
| scikit-learn DecisionTree | ml | Biblioteca padrão de ML, configuração fixada pelo enunciado, determinismo garantido por `random_state=42` |
| Léxico Python | nlp | Análise de sentimento sem dependência de modelo externo; funciona offline no container |
| Python CSV | dw, viz | Transformações simples sobre CSV; Spark seria overhead para 5 linhas |
| http.server + ThreadingHTTPServer | api | Stdlib Python, sem dependências externas; atende requisições concorrentes |
| AWS Glue + PySpark | aws-lab | Processamento serverless em escala; integra com S3, Glue Catalog e Athena |
| Terraform | aws-lab/infra | IaC para reprodutibilidade e `destroy` ao fim de cada sessão |

---

## 5. Arquitetura

![Arquitetura do pipeline](img/arquitetura.png)

### Decisões de desenho

**Duas camadas de execução:**
- **Local (container Docker):** todos os 11 estágios rodam via `run.sh` a partir da
  imagem `eclipse-temurin:17-jdk-jammy + Python 3.10`. O Spark roda em modo local
  (`local[*]`), usando todos os CPUs disponíveis.
- **Nuvem (AWS Glue):** o mesmo job PySpark processa o dataset em escala (5M eventos)
  no ambiente serverless do Glue 4.0, lendo de S3 e escrevendo nas camadas
  raw → silver → gold.

**Fluxo dos dados:**
1. `gerar_dados.py` → `data/amostra/` ou `aws-lab/data/escala/`
2. Upload para S3 `raw/`
3. Job Glue: raw → silver (validação, quarentena) → gold (agregações de negócio)
4. Crawler cataloga a gold no Glue Catalog
5. Athena consulta a gold via SQL
6. API local lê os CSVs/JSONs de saída dos estágios e os serve via HTTP

**Por que Parquet na gold:** leitura colunar com predicate pushdown reduz o volume
escaneado pelo Athena (cobrança por byte escaneado no Athena).

---

## 6. Riscos

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| Spark não inicia no container sem rede (DNS do hostname) | Alta (ocorreu) | Bloqueia rdd/sql | Adicionar hostname ao `/etc/hosts` no ENTRYPOINT |
| Credenciais AWS expiram durante a sessão do Learner Lab | Alta | Interrompe apply/job | Trabalhar em sessões curtas; `terraform destroy` ao sair |
| Versão de biblioteca diferente na correção | Média | Resultado numérico diverge | `requirements.txt` com versões fixadas |
| Dataset em escala muito grande para o Lab | Baixa | Job Glue falha por memória | Testar com `--volume` menor antes de rodar o volume completo |

---

## 7. Cronograma

| Fase | Entregáveis |
|---|---|
| **Fase 1** — Estrutura e estágios sem Spark | `run.sh`, `Dockerfile`, `src/wordcount.py`, `src/stream.py`, `src/nosql.py`, `src/ml.py`, `src/nlp.py`, `src/dw.py`, `src/viz.py` |
| **Fase 2** — Estágios Spark e pipeline | `src/rdd.py`, `src/sql.py`, `src/pipeline.py`, `src/api.py`, validação no container |
| **Fase 3** — Testes | `tests/test_*.py` (53 testes) |
| **Fase 4** — Documentação | `docs/fundamentos.md`, `docs/modelo-dimensional.md`, `docs/visualizacao.md`, `docs/analise.md`, `docs/planejamento.md`, `docs/api.md`, `docs/DECISOES.md` |
| **Fase 5** — AWS | `aws-lab/infra/`, `aws-lab/job/`, `aws-lab/REGRAS_SILVER.md`, `aws-lab/nuvem.md`, evidências |

---

## 8. Revisão pós-implementação

**O que mudou em relação ao planejado:**

- O ambiente de desenvolvimento tem Java 25, incompatível com Spark 3.5.
  Planejava validar os estágios Spark localmente antes do container; precisei ir direto
  ao container com JDK 17 (eclipse-temurin:17-jdk-jammy).
- O container sem rede (`--network none`) não resolve o hostname do container, causando
  falha no log4j do Spark. Resolvido adicionando `echo "127.0.0.1 $(hostname)"` ao
  ENTRYPOINT — não foi previsto no planejamento inicial.
- A imagem base `python:3.10-slim` não tem `openjdk-17` nos repositórios do Debian trixie.
  Migramos para `eclipse-temurin:17-jdk-jammy` e instalamos Python 3.10 sobre ela.
