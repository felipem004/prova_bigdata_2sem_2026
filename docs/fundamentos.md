# Fundamentos de Big Data — MercadoFacil

## 1. Características que definem o problema como Big Data

### Volume

O gerador produz 5 milhões de eventos por execução padrão (`--modo escala`). Cada evento
ocupa em média **~129 bytes** em JSONL (medido na amostra: 7.730 bytes ÷ 60 eventos).
Isso resulta em **~614 MB** apenas para `events.jsonl` em escala. Some os arquivos de
produtos, reviews e features: o dataset completo passa de **1 GB** em texto plano. Um
banco relacional de propósito geral já sentiria pressão; em produção real, onde a MercadoFacil
registra cada page-view e cada clique, o volume mensal facilmente ultrapassa a casa dos TB.

### Velocidade

A amostra tem 60 eventos em um intervalo de **60 minutos** (timestamps de 1 em 1 minuto,
verificados em `events.jsonl`). Extrapolando a escala: 5 milhões de eventos em 60 minutos
equivalem a **~1.389 eventos/segundo**. Um marketplace real com picos de Black Friday pode
chegar a dezenas de milhares de eventos/segundo. Esse ritmo exige ingestão em streaming
(estágio `stream`) e não pode esperar por um job batch diário para detectar anomalias ou
acionar recomendações em tempo real.

### Variedade

Os dados chegam em quatro formatos distintos:
- `events.jsonl` / `events.parquet` — eventos semi-estruturados e colunar;
- `products.json` — array JSON (documento);
- `reviews.jsonl` — texto livre (não-estruturado);
- `features.parquet` — tabela colunar derivada.

Nenhum formato é o mesmo. Isso exige pipelines que leem, normalizam e integram fontes
heterogêneas antes de qualquer análise — característica central do problema Big Data.

### Veracidade

A amostra de reviews contém textos com tokens fora dos léxicos positivo e negativo
(ex.: "razoavel cumpre o basico"), o que mostra ruído intrínseco. Os events podem ter
preços registrados no momento do evento, não no momento do catálogo — gerando inconsistências
entre `events.price` e `products.price` para o mesmo `product_id` (observado na amostra:
`product_id=2003` tem `price=304.99` no catálogo e aparece em eventos com esse mesmo valor,
mas nada garante isso em escala com preços dinâmicos). A veracidade impõe regras de validação
explícitas (camada silver na AWS).

---

## 2. Estratégia de escalabilidade

**Escolha: escalabilidade horizontal com processamento distribuído em memória (Spark)**

O pipeline usa Apache Spark (local no container, Glue na AWS), que divide os dados em
partições processadas em paralelo por múltiplos workers. A estratégia é **scale-out**:
acrescentar workers em vez de aumentar a máquina.

**Justificativa para a MercadoFacil:**

- O gargalo é o volume de eventos (`events.parquet` em escala > 600 MB em texto, muito maior
  em Parquet comprimido, mas de acesso muito mais rápido). O Spark lê Parquet colunar e
  aplica predicate pushdown: em consultas de `purchase`, ignora fisicamente as colunas e
  linhas que não interessam.
- A agregação de receita por categoria é um `groupBy + sum`: operação embaraçosamente
  paralela, que o Spark distribui sem coordenação custosa entre partições.
- O modelo de dados evolui (novos campos, novos tipos de evento): Spark lida com schema
  evolution via Parquet sem reestruturar tabelas.

**Trade-offs:**

- O Spark tem latência de startup (segundos a minutos); não é adequado para consultas de
  menos de 1 segundo. Para lookups pontuais de produto, um banco NoSQL seria mais rápido.
- Em escala local (container único), o paralelismo é limitado à CPU disponível. O ganho real
  aparece no cluster (AWS Glue / EMR).
- O custo de um cluster Spark é maior que um job SQL em banco relacional para volumes
  abaixo de ~100 GB — para a MercadoFacil pequena, um banco relacional simples bastaria;
  o Spark justifica-se quando o volume cresce ou quando a variedade de fontes exige ETL complexo.

---

## 3. Riscos éticos e de privacidade

### Dados que exigem atenção

| Dado | Sensibilidade | Base legal exigida |
|---|---|---|
| `user_id` + histórico de eventos | Perfil comportamental completo | LGPD art. 7º — consentimento ou legítimo interesse |
| `reviews.text` | Pode conter dados pessoais (nomes, endereços) | LGPD art. 7º e 11º |
| `price` por usuário | Inferência de renda ou hábitos financeiros | LGPD art. 11º (dado sensível indireto) |

### Norma aplicável

**LGPD (Lei nº 13.709/2018)**, que se aplica a qualquer operação com dados de pessoas
físicas no Brasil. Pontos críticos:

- **Art. 6º**: os dados devem ser coletados para finalidades específicas e não processados
  de forma incompatível com elas. Usar o histórico de compras para precificação dinâmica
  por perfil pode ferir a finalidade declarada na coleta.
- **Art. 18º**: o titular tem direito de acesso, correção e exclusão. O pipeline deve
  suportar exclusão de todos os eventos de um `user_id` (direito ao esquecimento).
- **Art. 46º**: obrigação de adotar medidas técnicas de segurança.

### Medidas que adotaria

1. **Pseudonimização do `user_id`**: substituir por hash unidirecional antes de qualquer
   análise exploratória. O mapeamento original fica em cofre separado, acessível só para
   exercício do direito ao esquecimento.
2. **Controle de acesso por camada**: a camada raw (AWS S3) fica restrita à equipe de
   engenharia; a gold, desnominalizada e agregada, é acessível a analistas.
3. **Retenção limitada**: eventos brutos retidos por 90 dias; dados agregados (gold),
   indefinidamente. Política registrada no catálogo.
4. **Auditoria de acesso**: logs do CloudTrail para rastrear quem acessou dados de usuários.

---

## 4. HDFS — cálculo de blocos para `events.jsonl` em escala

**Parâmetros:**
- Tamanho do arquivo: **~614 MB** (5 milhões de eventos × 128,8 bytes médios/evento,
  medido na amostra seed 42)
- Tamanho do bloco HDFS: **128 MB** (padrão do Hadoop 2+)
- Fator de replicação: **3** (padrão recomendado para tolerância a falhas)

**Conta:**

```
Número de blocos = ⌈ 614 MB / 128 MB ⌉ = ⌈ 4,80 ⌉ = 5 blocos
Espaço bruto     = 5 blocos × 128 MB × 3 réplicas = 1.920 MB ≈ 1,88 GB
```

**O que cada parâmetro garante:**

- **Bloco de 128 MB**: cada bloco é a unidade mínima de leitura e de agendamento de tarefa.
  Com 5 blocos, o Spark (ou MapReduce) pode lançar até 5 tarefas paralelas para processar
  o arquivo, uma por bloco, sem dependência entre elas — isso é a base do paralelismo
  de dados.
- **Fator de replicação 3**: cada bloco existe em 3 DataNodes diferentes. Se um nó falha
  durante o processamento, o NameNode redireciona a leitura para uma das duas réplicas
  restantes sem interromper o job. Para a MercadoFacil, isso significa que a falha de um
  servidor físico não derruba o pipeline de receita noturno.

O custo da replicação é o espaço adicional: **1,88 GB para armazenar 614 MB**. Em produção,
onde o dataset em escala pode ter TB de eventos anuais, o fator de replicação 3 triplica
o custo de armazenamento — motivo pelo qual alguns clusters migram para código de apagamento
(erasure coding) em dados frios, reduzindo o overhead para ~1,5×.
