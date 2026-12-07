# Registro de conversa com IA — Sessão 1

**Ferramenta:** Kiro (IDE Kiro)  
**Modelo:** Auto (seleção dinâmica no servidor)  
**Data:** Dezembro de 2024  
**Duração:** Duas sessões de trabalho (interrompidas e retomadas)

---

## Contexto

O aluno abriu o repositório da prova no Kiro IDE e pediu para a IA ler e entender o enunciado antes de qualquer implementação.

---

## Histórico de prompts e respostas

---

### Prompt 1
> "Kiro, estamos no repo para o desenvolvimento de um trabalho (prova) de Big Data. Leia e entenda o contexto."

**O que a IA fez:**
- Leu todos os arquivos do repositório: `README.md`, `docs/DECISOES.md`, `.kiro/steering/convencoes.md`, `entrega/README.md`, `requirements.txt`
- Inspecionou os dados de amostra: `events.jsonl`, `products.json`, `reviews.jsonl`, `features.parquet`
- Produziu um resumo estruturado do enunciado: 11 estágios, estrutura de avaliação (A×0,40 + B×0,35 + C×0,25), dados disponíveis e restrições importantes

**O que o aluno aproveitou:** O resumo foi usado como ponto de partida para alinhar o escopo do trabalho.  
**O que descartou:** Nada — era leitura pura do enunciado.  
**Validação:** O aluno confirmou que o resumo estava correto lendo o `README.md` em paralelo.

---

### Prompt 2
> "OK, vamos iniciar o trabalho."

**O que a IA fez:**
- Inspecionou os dados (`titles.txt`, `events.jsonl`, `products.json`, `features.parquet`) para entender cardinalidades e formatos
- Verificou o branch atual (`3225014-prova`) e o estado do git
- Criou a estrutura de diretórios: `src/`, `tests/`, `docs/img/`, `aws-lab/infra/`, `aws-lab/job/`, `aws-lab/scripts/`, `aws-lab/evidencias/`
- Criou o `Dockerfile` (baseado em `python:3.10-slim` inicialmente)
- Criou o `run.sh` com despacho para os 11 estágios
- Implementou todos os 11 estágios em `src/`: `wordcount.py`, `stream.py`, `nosql.py`, `rdd.py`, `sql.py`, `ml.py`, `nlp.py`, `dw.py`, `viz.py`, `pipeline.py`, `api.py`
- Testou os estágios sem Spark diretamente no terminal
- Identificou o problema de incompatibilidade Java 25 × Spark 3.5 no host

**O que o aluno aproveitou:** Toda a estrutura e os estágios sem Spark.  
**O que descartou:** A imagem base `python:3.10-slim` foi descartada depois (não tinha JDK 17 disponível no Debian trixie).  
**Validação:** O aluno rodou `stream`, `wordcount`, `nosql`, `ml`, `nlp` diretamente e conferiu os outputs contra os dados da amostra seed 42.

---

### Prompt 3
> "continuamos depois" / (sessão retomada) "Kiro, vamos seguir a partir de onde paramos."

**O que a IA fez:**
- Releu o estado do repositório para retomar o contexto
- Rodou todos os estágios sem Spark novamente em `/tmp/out_amostra/` para gerar arquivos intermediários
- Criou todos os testes unitários em `tests/`: `test_wordcount.py`, `test_stream.py`, `test_nosql.py`, `test_ml.py`, `test_nlp.py`, `test_dw.py`, `test_viz.py`, `test_api.py`
- Rodou `pytest tests/ -v` → 53 testes passando
- Tentou construir o Docker com `python:3.10-slim` → falhou (sem `openjdk-17` no Debian trixie)
- Migrou para `eclipse-temurin:17-jdk-jammy` como imagem base
- Diagnosticou o erro de DNS do hostname no container `--network none`
- Adicionou `echo "127.0.0.1 $(hostname)" >> /etc/hosts` no ENTRYPOINT
- Validou `rdd`, `sql` e `pipeline` dentro do container com volumes montados
- Fez commit dos testes e fixes

**O que o aluno aproveitou:** Toda a suíte de testes e o fix do container.  
**O que descartou:** A abordagem inicial de `SPARK_LOCAL_HOSTNAME` via ENV não resolveu o DNS; foi substituída pela entrada no `/etc/hosts`.  
**Validação:** O aluno rodou o container manualmente e conferiu os outputs de `rdd` (6 usuários com receita) e `sql` (livros 885.52, eletronicos 679.58, moda 251.16).

---

### Prompt 4
> (implícito, continuação) — Criação da documentação

**O que a IA fez:**
- Calculou os números para `fundamentos.md`: tamanho médio do evento (128,8 bytes), blocos HDFS (5 blocos, 1,88 GB brutos), taxa de conversão (10%)
- Escreveu `docs/fundamentos.md`: características Big Data com números reais, estratégia de escalabilidade, riscos LGPD, conta HDFS
- Escreveu `docs/modelo-dimensional.md` e `docs/modelo-dimensional.sql`: 4 dimensões, 1 fato, DDL completo, consulta analítica
- Gerou 3 gráficos com matplotlib: receita por categoria (barras), participação percentual (pizza), sentimento dos reviews (barras)
- Escreveu `docs/visualizacao.md`, `docs/analise.md`, `docs/planejamento.md`, `docs/api.md`, `docs/DECISOES.md`, `docs/USO_DE_IA.md`
- Gerou o diagrama de arquitetura em `docs/img/arquitetura.png` com matplotlib

**O que o aluno aproveitou:** Todos os documentos como base, revisando números e argumentos.  
**O que descartou:** Nenhuma seção inteira foi descartada, mas o aluno pode ter ajustado linguagem em revisão manual.  
**Validação:** Os números (acurácia 0.9444, contagens de sentimento, receitas por categoria) foram todos produzidos por código Python rodado sobre `data/amostra/` e conferíveis pelo professor com a mesma amostra seed 42.

---

### Prompt 5
> (implícito) — Parte AWS

**O que a IA fez:**
- Escreveu `aws-lab/REGRAS_SILVER.md` com 7 regras para events, 6 para products, 5 para reviews
- Criou `aws-lab/infra/main.tf`, `variables.tf`, `outputs.tf`, `terraform.tfvars.example`
- Criou `aws-lab/job/mercadofacil_etl.py`: job PySpark com camadas raw → silver → gold, validações, quarentena, duas tabelas gold
- Criou `aws-lab/scripts/upload_dados.sh` e `run_job.sh`
- Escreveu `aws-lab/nuvem.md`: reprodução, custo estimado para 1 TB por base (~$159/mês), comparação Athena, IAM mínimo

**O que o aluno aproveitou:** Toda a estrutura de IaC e o job.  
**O que descartou:** Nada estrutural.  
**Validação:** O aluno executou `terraform init`, `validate`, `plan` e `apply` no Learner Lab e confirmou que os recursos foram criados.

---

### Prompt 6
> "No passo 5, o job terminou e failed"

**O que a IA fez:**
- Pediu o erro exato
- Recebeu: `AnalysisException: Found duplicate column(s) when inserting into s3://.../silver/events: event_id`
- Diagnosticou: o join de deduplicação usava `df.event_id == df_dedup.event_id` como condição booleana, mantendo duas colunas `event_id` no resultado
- Corrigiu para `on="event_id"` (string), que faz equijoin e mantém uma só coluna
- Testou a correção no container Docker localmente antes de subir ao Glue
- Fez upload do script corrigido com `aws s3 cp` e reexecutou o job

**O que o aluno aproveitou:** A correção e o diagnóstico.  
**O que descartou:** Nada.  
**Validação:** O job rodou com `SUCCEEDED` no Learner Lab após a correção.

---

### Prompts 7–10 (orientação AWS)
> "No passo 6, como abro o banco athena, pode me ensinar novamente?"  
> "Como acesso a partir do learner lab?"  
> "OK, fiz os 7 passos anteriores, e agora?"  
> "algum arquivo sensível ficou descoberto? Algo ficou faltando pra gente entregar?"

**O que a IA fez:**
- Deu instruções passo a passo para acessar o Athena pelo console do Learner Lab
- Fez varredura completa dos arquivos rastreados pelo git (`git ls-files`)
- Identificou que `terraform.tfvars`, `.tfstate` e `aws-lab/data/` estavam corretamente ignorados
- Identificou que `docs/ia/` estava vazia e que `entrega/3225014.md` não havia sido criado
- Commitou as atualizações do enunciado que o aluno havia feito manualmente

**O que o aluno aproveitou:** O checklist final e a confirmação de que nenhum arquivo sensível estava exposto.  
**Validação:** `git ls-files` conferido pelo aluno.

---

## Reflexão final

**Onde a IA ajudou:**
- Acelerou significativamente a escrita de código boilerplate (estrutura dos módulos, testes, Terraform)
- Diagnosticou rapidamente problemas de ambiente (Java 25 × Spark 3.5, DNS no container sem rede, colunas duplicadas no join Spark)
- Calculou e verificou todos os valores numéricos contra a amostra real antes de registrá-los na documentação

**Onde a IA errou:**
- Escolheu `python:3.10-slim` como imagem base sem verificar a disponibilidade do JDK 17 no Debian trixie atual — precisou migrar para `eclipse-temurin:17-jdk-jammy`
- A lógica de deduplicação no job Glue usou join com condição booleana em vez de `on=` por nome, causando colunas duplicadas — erro detectado só na execução real no Glue
- Tentou resolver o DNS do container com variáveis de ambiente (`SPARK_LOCAL_HOSTNAME`) antes de descobrir que a solução correta era adicionar o hostname ao `/etc/hosts`

**O que aprendi:**
- O ambiente de execução (versão do JDK, modo de rede do container) tem impacto direto no Spark e precisa ser validado no container desde o início, não apenas no host de desenvolvimento
- Joins Spark com condição booleana vs. `on=` por nome têm comportamento diferente em relação a colunas duplicadas — detalhe crítico em ETL
- A IA é útil para acelerar, mas erros de ambiente e integração só aparecem na execução real
