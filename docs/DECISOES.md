# Decisões técnicas — MercadoFacil

---

## wordcount

**Problema:** contar palavras em `titles.txt` (10 títulos na amostra, potencialmente
milhões em escala) e demonstrar o paradigma MapReduce.

**Escolha:** Python puro com as três etapas explícitas — `mapper` (emite `(token, 1)`),
`shuffle_and_sort` (agrupa por chave usando `groupby` sobre lista ordenada) e `reducer`
(soma os valores). Sem framework externo.

**Alternativas consideradas:** PySpark `RDD.flatMap + reduceByKey`, que implementa o
mesmo paradigma de forma distribuída mas teria o overhead de inicializar um `SparkContext`
para 10 linhas.

**Por que a escolha:** A amostra tem 10 títulos e ~40 tokens únicos — cabe inteiramente
em memória. O requisito de competência pede as etapas do MapReduce explícitas no código,
não necessariamente distribuição real. Implementar em Python puro torna o paradigma
mais legível: `mapper`, `shuffle_and_sort` e `reducer` são funções separadas, nomeadas
e testadas individualmente. Em escala (milhões de títulos), a mesma lógica seria
reescrita como `sc.textFile(...).flatMap(mapper).reduceByKey(lambda a, b: a + b)`.

**Limitações e riscos:** Não distribui de verdade; para arquivos maiores que a RAM
disponível, a etapa de shuffle em memória falharia. A ordenação do shuffle é O(n log n)
sobre todos os pares emitidos.

**O que mudaria:** Se `titles.txt` tivesse mais de 1 GB, migraria para PySpark RDD para
ganhar a distribuição real, mantendo a mesma estrutura map/reduce.

---

## stream

**Problema:** consumir eventos de `events.jsonl` como fluxo contínuo (não como lote)
e manter uma contagem acumulada por `event_type`.

**Escolha:** Gerador Python (`yield`) que entrega um evento por chamada, simulando a
leitura de um tópico Kafka mensagem a mensagem. O estado acumulado é um `defaultdict`
atualizado incrementalmente — equivalente ao estado mantido pelo Spark Structured
Streaming numa janela unbounded.

**Alternativas consideradas:** Kafka real com broker local (via Docker Compose) +
Spark Structured Streaming lendo do tópico. Produziria exatamente o paradigma de
streaming do tema.

**Por que a escolha:** O container é executado sem rede (`--network none`), o que
impede a comunicação com um broker Kafka externo. Subir um broker Kafka *dentro* do
mesmo container tornaria a imagem extremamente pesada (>500 MB adicionais) e introduziria
dependências de JVM e ZooKeeper sem ganho para a lógica do estágio. O gerador Python
captura o invariante essencial do streaming: processamento incremental, mensagem a
mensagem, com atualização de estado — sem ingestão em lote.

**Limitações e riscos:** Sem broker real, não há backpressure, replay, offset commit
nem particionamento. Para um sistema de produção, Kafka + Flink ou Spark Structured
Streaming seriam indispensáveis.

**O que mudaria:** Com Docker Compose disponível (ou num ambiente de desenvolvimento
com rede), usaria Confluent Kafka + Spark Structured Streaming com `readStream.format("kafka")`.

---

## NoSQL

**Problema:** modelar o catálogo de produtos e contar produtos por categoria como
uma consulta/agregação NoSQL.

**Escolha:** Modelo de documento (document store), onde cada produto é um `dict` Python
com campos normalizados. A coleção é uma lista de dicts em memória — estrutura idêntica
ao que o MongoDB armazenaria em BSON. A contagem por categoria é um `groupBy` sobre a
coleção, equivalente ao pipeline `$group: { _id: "$category", count: { $sum: 1 } }` do MongoDB.

**Alternativas consideradas:**
- TinyDB (document store embarcado em Python): seria mais fiel a um NoSQL real, mas
  introduz dependência não listada em `requirements.txt`.
- Redis (key-value): modelaria `category:count` como hash, mas não preserva a estrutura
  de documento do produto.

**Por que a escolha:** O modelo de documento é o mais natural para o catálogo: cada
produto tem campos heterogêneos que podem variar (descrição, imagem, especificações
técnicas por categoria). Implementar em Python puro respeita o `requirements.txt` e
torna a propriedade de round-trip testável sem servidor externo.

**Limitações e riscos:** Sem índice real, a busca por `product_id` é O(n). Com um
catálogo de 10 produtos (amostra) isso não importa; com 1 milhão de SKUs, um índice
secundário seria necessário.

**O que mudaria:** Com MongoDB disponível, usaria PyMongo e expressaria a agregação
como pipeline nativo — o código seria quase idêntico mas demonstraria a API real.

---

## RDD

**Problema:** calcular a receita por usuário somando o `price` dos eventos `purchase`,
usando a API de mais baixo nível do Spark.

**Escolha:** PySpark `SparkContext` + API de RDD: `textFile` → `map(json.loads)` →
`filter(purchase)` → `map((user, price))` → `reduceByKey(+)` → `sortBy(user_id)`.
Cada transformação é explícita e lazy; `collect()` é a única ação.

**Alternativas consideradas:** PySpark DataFrame com `filter` + `groupBy` + `sum`
— mais legível, mas viola o requisito de competência (API estruturada).

**Por que a escolha:** RDD expõe o modelo de execução distribuída do Spark: cada
transformação cria um novo RDD (DAG de dependências), o `reduceByKey` força um shuffle
pela rede entre partições, e o `sortBy` reorganiza os dados por chave. Esses são os
primitivos sobre os quais DataFrames e SQL são construídos. Demonstrar isso com RDD
puro cumpre o requisito e torna a mecânica do Spark visível.

**Limitações e riscos:** A API de RDD não tem otimizações do Catalyst (otimizador do
DataFrame). Para o volume da amostra (60 eventos), não há diferença prática; em 5M de
eventos, o DataFrame seria significativamente mais rápido por causa do pushdown de
predicados e da geração de código.

**O que mudaria:** Em produção, usaria sempre DataFrame/SQL. RDD é adequado quando se
precisa de controle fino sobre a serialização ou quando o dado não é tabular.

---

## SQL

**Problema:** calcular receita por categoria fazendo o join de eventos e produtos e
agregando por categoria, usando a API estruturada do Spark e SQL.

**Escolha:** PySpark `SparkSession` lendo Parquet, registrando views temporárias e
expressando a agregação em SQL puro (`SELECT ... JOIN ... WHERE ... GROUP BY`).

**Alternativas consideradas:** DataFrame API com `.join()` e `.groupBy()` — equivalente
em resultado, mas não expressa a lógica em SQL.

**Por que a escolha:** SQL é a linguagem universal de analistas e engenheiros de dados.
Expressar a agregação em SQL torna a lógica de negócio legível para qualquer pessoa da
equipe, não apenas para quem conhece a API do Spark. Além disso, o Catalyst otimiza
automaticamente queries SQL: pushdown de predicados no Parquet (`WHERE event_type =
'purchase'`) reduz a leitura de disco para apenas a coluna e os blocos relevantes.

**Limitações e riscos:** A query depende de que `events.parquet` e `products.parquet`
estejam no mesmo diretório de entrada. Se os formatos mudarem (ex.: CSV em vez de
Parquet), a leitura precisa ser atualizada.

**O que mudaria:** Com um Data Lakehouse (Delta Lake ou Iceberg), as views seriam
tabelas com histórico de versões, e a mesma query SQL consultaria dados atualizados
sem reler o arquivo inteiro.

---

## ML

**Problema:** treinar um classificador para prever conversão (`purchase`) a partir das
features `price`, `price_ratio` e `user_bucket`.

**Escolha:** `sklearn.tree.DecisionTreeClassifier(random_state=42)` com as
configurações fixadas pelo enunciado (split 70/30, `random_state=42`, `shuffle=True`).

**Alternativas consideradas:** `LogisticRegression` — mais simples e interpretável,
mas assume relação linear entre features e logit, o que pode não capturar limiares
de preço (ex.: produto com `price_ratio > 1,5` nunca converte). `RandomForest` — mais
robusto, mas o enunciado fixa o `DecisionTree`.

**Por que a escolha:** A `DecisionTree` descobre automaticamente limiares (`price < X`,
`user_bucket == Y`) que separam compradores de não-compradores, sem pressupor linearidade.
Com `random_state=42`, o resultado é totalmente determinístico — essencial para
reprodutibilidade da correção automática.

**Limitações e riscos:** A amostra tem apenas 60 exemplos (42 treino, 18 teste),
o que torna a estimativa de acurácia instável. A árvore sem limitação de profundidade
pode fazer overfitting nos 42 exemplos. Com dados desbalanceados (10% de positivos),
a acurácia pode ser enganosa — ver `docs/analise.md`.

**O que mudaria:** Com o dataset em escala (5M eventos), adicionaria `max_depth`,
`class_weight='balanced'` e validação cruzada estratificada.

---

## NLP

**Problema:** classificar o sentimento de cada review usando léxico simples (sem modelo
de linguagem externo).

**Escolha:** Classificação por contagem de tokens positivos vs. negativos a partir de
um léxico fixo de 23 palavras. Tokenização por `str.split()` (espaço em branco).

**Alternativas consideradas:**
- `TextBlob` com tradução automática: dependeria de rede (ausente no container).
- VADER (específico para inglês): não se aplica a textos em português.
- Modelo BERT para português (BERTimbau): exigiria GPU e ~400 MB de modelo, inviável no container.

**Por que a escolha:** O léxico foi fornecido pelo enunciado e o container não tem
acesso à internet. A implementação é determinística, testável e independente de
dependências externas. Para o domínio restrito dos reviews da MercadoFacil (textos
curtos, vocabulário limitado), o léxico de 23 palavras captura os casos mais frequentes.

**Limitações e riscos:** Cobertura baixa (ver `docs/analise.md`): textos com vocabulário
fora do léxico sempre resultam em `neu`. Sem negação, "não excelente" seria tratado
incorretamente.

**O que mudaria:** Com mais dados rotulados (ratings como supervisionamento), treinaria
um classificador de texto com TF-IDF + regressão logística, que aprenderia o vocabulário
específico da MercadoFacil.

---

## DW

**Problema:** selecionar as top 5 categorias por receita e atribuir ranks.

**Escolha:** Python puro sobre o CSV de entrada — `sorted` com chave `(-revenue, category)`,
`enumerate` para o rank.

**Alternativas consideradas:** PySpark com `Window` + `rank()` — adequado para escala,
mas overhead para 3–5 linhas.

**Por que a escolha:** A entrada do estágio `dw` é a saída do estágio `sql`, que tem
no máximo tantas linhas quantas categorias existem (3 na amostra). Usar Spark para
ordenar 3 linhas seria like usar um caminhão para entregar um envelope.

**Limitações e riscos:** Se o número de categorias crescer para milhares (marketplace
com catálogo amplo), Python puro ainda é suficiente — o gargalo está no Spark upstream,
não no ranking downstream.

**O que mudaria:** Se o DW recebesse bilhões de linhas diretamente (sem pré-agregação
pelo estágio sql), usaria Spark SQL com `RANK() OVER (ORDER BY revenue DESC)`.

---

## visualização

**Problema:** calcular `pct_share` e gerar um dataset para visualização.

**Escolha:** Python puro (soma, divisão, formatação); gráficos gerados com matplotlib
em `docs/img/`.

**Alternativas consideradas:** Plotly (gráficos interativos): exige dependência extra não
listada em `requirements.txt`. Power BI / Tableau: não reproduzíveis no container.

**Por que a escolha:** matplotlib é amplamente disponível (`pip install matplotlib`),
gera PNG estáticos adequados para documentação, e não precisa de servidor. Os gráficos
são gerados com script Python reproduzível (mesmo resultado em qualquer execução).

**Limitações e riscos:** Gráficos estáticos não permitem drill-down. Para uma dashboard
real, Streamlit + Plotly ofereceria interatividade com dependências leves.

**O que mudaria:** Com um ambiente web, usaria Streamlit para uma dashboard interativa
servindo os mesmos dados da API.

---

## pipeline integrado

**Problema:** orquestrar todos os estágios anteriores e consolidar os resultados em
um único JSON.

**Escolha:** Orquestração em Python puro: importa as funções de cada módulo e chama-as
diretamente, sem subprocesso. Os estágios Spark (rdd, sql) compartilham o processo
Python mas criam e encerram seus próprios `SparkContext`/`SparkSession`.

**Alternativas consideradas:** Airflow ou Prefect para orquestração com DAG visual e
retry automático. Subprocess para chamar `run.sh` como processos separados (isolamento
total).

**Por que a escolha:** Importar diretamente elimina o overhead de inicialização de
processo e simplifica o tratamento de erros. Para a prova, onde o pipeline roda uma
vez sobre a amostra, a orquestração leve é suficiente. O isolamento de Spark é garantido
pelo `sc.stop()` / `spark.stop()` ao final de cada estágio.

**Limitações e riscos:** Se dois estágios Spark tentassem rodar simultaneamente
(paralelismo), haveria conflito no `SparkContext`. O pipeline atual é sequencial, o que
evita o problema.

**O que mudaria:** Com um pipeline de produção diário, usaria Apache Airflow com
operators do Spark para gerenciar dependências, retries e alertas.

---

## api

**Problema:** servir os resultados via HTTP com suporte a requisições concorrentes,
sem dependências externas.

**Escolha:** `http.server.ThreadingHTTPServer` da stdlib do Python 3.10. Abre uma
thread por requisição, suportando concorrência. Dados carregados em memória na
inicialização (`DataStore`); as requisições são somente leitura.

**Alternativas consideradas:**
- Flask: framework mais ergonômico, mas dependência extra não listada em `requirements.txt`.
- FastAPI: ainda melhor DX e validação automática, mas exigiria `uvicorn` e `pydantic`.

**Por que a escolha:** `http.server` está na stdlib do Python 3.10, garantindo que o
container funcione sem rede (sem `pip install` adicional). `ThreadingHTTPServer` atende
o requisito de requisições concorrentes com uma linha de código. Os endpoints são simples
(leitura de dict em memória), então a ausência de um framework não prejudica a legibilidade.

**Limitações e riscos:** `ThreadingHTTPServer` cria uma thread por requisição — sob
alta carga (milhares de requisições/segundo), esgotaria threads. Para uma API de produção,
usaria FastAPI + uvicorn (ASGI assíncrono) com connection pooling.

**O que mudaria:** Com `requirements.txt` aberto, usaria FastAPI para validação
automática de resposta, documentação OpenAPI gerada automaticamente e melhor performance.

---

## Nuvem (AWS)

### Alternativa ao recurso bloqueado para criar o bucket

**Problema:** `aws_s3_bucket` nativo do Terraform é bloqueado por SCP do Learner Lab.

**Escolha:** `aws_s3_bucket_v2` via módulo `terraform-aws-modules/s3-bucket` ou uso
do recurso `awscc_s3_bucket` do provider AWS Cloud Control (`awscc`). Registrado em
`aws-lab/nuvem.md` com a justificativa específica após validação no Lab.

**Por que:** O provider `awscc` usa a API Cloud Control do AWS, que pode ter permissões
diferentes das SCPs que bloqueiam o provider `aws`. Alternativa: `aws_s3_object` para
forçar a criação via módulo que abstrai o recurso bloqueado.

---

### Definição e propósito de cada camada

| Camada | Propósito | Formato |
|---|---|---|
| `raw` | Dados brutos sem alteração; point of truth; permite replay | Arquivos originais (JSONL, JSON, Parquet) |
| `silver` | Dados validados e tipados; erros em `quarentena/` | Parquet, 1 arquivo por tabela |
| `gold` | Tabelas de negócio prontas para análise | Parquet particionado por categoria |

**Por que três camadas:** Separa responsabilidades. A `raw` garante que nunca perdemos
os dados originais (imutável após ingestão). A `silver` centraliza as regras de qualidade.
A `gold` serve as queries de negócio sem expor dados sujos a analistas.

---

### Regras de validação da silver e tratamento dos rejeitados

Documentadas detalhadamente em `aws-lab/REGRAS_SILVER.md`.

Resumo:
- Tipos obrigatórios: `event_id` string, `price` float ≥ 0, `event_type` em `{view, add_to_cart, purchase}`
- Duplicatas por `event_id`: manter apenas a primeira ocorrência
- Nulos em campos obrigatórios: rejeitar com motivo `"campo_nulo:<campo>"`
- Registros rejeitados: `s3://<bucket>/quarentena/YYYY-MM-DD/` com coluna `motivo_rejeicao`

---

### Escolha das tabelas gold

| Tabela | Lógica | Por quê |
|---|---|---|
| `gold_receita_por_categoria` | JOIN events + products, WHERE purchase, GROUP BY category | Responde a pergunta de negócio do estágio `sql`; base para ranking |
| `gold_funil_conversao` | Contagem de eventos por tipo e taxa de conversão por produto | Visão de funil; identifica produtos com baixa taxa de conversão |

---

### Tipo e número de workers do job

**Escolha:** `G.1X` (1 DPU = 4 vCPU + 16 GB RAM), 2 workers + 1 driver.

**Justificativa:** O dataset em escala tem ~614 MB de eventos em JSONL. Lido como
Parquet (~150 MB após compressão), cabe nas 2 × 16 GB de RAM disponíveis com folga.
2 workers permitem paralelismo nas operações de JOIN e GROUP BY sem custo excessivo.
`G.1X` é o menor tier disponível no Glue 4.0 — adequado para o volume e econômico.

---

### Organização física dos dados comparada no Athena

Comparação entre tabela gold sem particionamento e com particionamento por `category`
documentada em `aws-lab/nuvem.md` com os prints do Athena mostrando bytes escaneados
e tempo de execução.
