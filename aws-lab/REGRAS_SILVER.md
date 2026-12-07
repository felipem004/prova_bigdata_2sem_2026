# Regras da Camada Silver — MercadoFacil

A camada silver transforma os dados brutos da `raw` em registros validados, tipados e
sem duplicatas. Registros que violam qualquer regra vão para `quarentena/` com a
coluna `motivo_rejeicao`.

---

## Tabela `events`

Fonte: `s3://<bucket>/raw/events.parquet`

| # | Campo | Regra | Motivo de rejeição |
|---|---|---|---|
| 1 | `event_id` | Não nulo; string não vazia | `campo_nulo:event_id` |
| 2 | `event_id` | Único (primeira ocorrência prevalece) | `duplicata:event_id` |
| 3 | `user_id` | Não nulo; inteiro > 0 | `campo_nulo:user_id` ou `valor_invalido:user_id` |
| 4 | `product_id` | Não nulo; inteiro > 0 | `campo_nulo:product_id` |
| 5 | `event_type` | Valor em `{view, add_to_cart, purchase}` | `event_type_invalido:<valor>` |
| 6 | `price` | Não nulo; float ≥ 0 | `campo_nulo:price` ou `preco_negativo:<valor>` |
| 7 | `ts` | Não nulo; inteiro > 0 (epoch Unix) | `campo_nulo:ts` |

**Deduplicação:** quando há mais de um evento com o mesmo `event_id`, mantém a linha
com menor índice de posição no arquivo (primeira ocorrência); as demais vão para quarentena
com motivo `duplicata:event_id`.

---

## Tabela `products`

Fonte: `s3://<bucket>/raw/products.parquet`

| # | Campo | Regra | Motivo de rejeição |
|---|---|---|---|
| 1 | `product_id` | Não nulo; inteiro > 0 | `campo_nulo:product_id` |
| 2 | `product_id` | Único | `duplicata:product_id` |
| 3 | `category` | Não nulo; string não vazia | `campo_nulo:category` |
| 4 | `brand` | Não nulo; string não vazia | `campo_nulo:brand` |
| 5 | `price` | Não nulo; float ≥ 0 | `campo_nulo:price` ou `preco_negativo:<valor>` |
| 6 | `title` | Não nulo; string não vazia | `campo_nulo:title` |

---

## Tabela `reviews`

Fonte: `s3://<bucket>/raw/reviews.jsonl`

| # | Campo | Regra | Motivo de rejeição |
|---|---|---|---|
| 1 | `review_id` | Não nulo; string não vazia | `campo_nulo:review_id` |
| 2 | `review_id` | Único | `duplicata:review_id` |
| 3 | `product_id` | Não nulo; inteiro > 0 | `campo_nulo:product_id` |
| 4 | `rating` | Inteiro em [1, 5] | `rating_invalido:<valor>` |
| 5 | `text` | Não nulo; string não vazia | `campo_nulo:text` |

---

## Destino da quarentena

Registros rejeitados são gravados em:

```
s3://<bucket>/quarentena/
  events/
  products/
  reviews/
```

Cada arquivo de quarentena tem o schema original da tabela mais a coluna adicional:

```
motivo_rejeicao: string  — código da regra violada (ex.: "duplicata:event_id")
```

Formato: Parquet (mesmo formato da silver), particionado por data de execução do job.

---

## Ordem de aplicação das regras

1. Verificação de nulos (regras de campo_nulo)
2. Verificação de tipos e domínios (event_type, price, rating)
3. Deduplicação (dentro de cada tabela, independentemente)

Registros que violam mais de uma regra são rejeitados com o motivo da **primeira
regra violada** na ordem acima.
