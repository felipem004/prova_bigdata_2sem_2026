# Modelo Dimensional — MercadoFacil

## Grão

**Um evento de e-commerce** (view, add_to_cart ou purchase) por usuário, produto e momento.
Cada linha da tabela fato representa um único evento registrado pelo sistema.

**Justificativa do grão:** o nível mais atômico possível permite responder perguntas de
qualquer granularidade (diária, mensal, por categoria, por usuário) sem pré-agregação.
Pré-agregar no fato (ex.: receita diária) impediria análises de funil de conversão
usuário a usuário.

---

## Tabelas Dimensão

### `dim_tempo`
| Coluna | Tipo | Descrição |
|---|---|---|
| `tempo_sk` | INT (PK) | Surrogate key |
| `ts_epoch` | BIGINT | Timestamp original em segundos |
| `data` | DATE | Data do evento |
| `hora` | TINYINT | Hora do dia (0–23) |
| `dia_semana` | TINYINT | 1 = Segunda, 7 = Domingo |
| `mes` | TINYINT | Mês (1–12) |
| `ano` | SMALLINT | Ano |
| `trimestre` | TINYINT | Trimestre (1–4) |

### `dim_produto`
| Coluna | Tipo | Descrição |
|---|---|---|
| `produto_sk` | INT (PK) | Surrogate key |
| `product_id` | INT | Chave natural do sistema fonte |
| `titulo` | VARCHAR(500) | Título do produto |
| `categoria` | VARCHAR(100) | Categoria (eletronicos, livros, moda) |
| `marca` | VARCHAR(100) | Marca |
| `preco_catalogo` | DECIMAL(10,2) | Preço vigente no catálogo |

### `dim_usuario`
| Coluna | Tipo | Descrição |
|---|---|---|
| `usuario_sk` | INT (PK) | Surrogate key |
| `user_id` | INT | Chave natural do sistema |
| `user_bucket` | TINYINT | Faixa de comportamento (0–9, derivada) |

### `dim_tipo_evento`
| Coluna | Tipo | Descrição |
|---|---|---|
| `tipo_evento_sk` | TINYINT (PK) | Surrogate key |
| `event_type` | VARCHAR(20) | view, add_to_cart, purchase |
| `gera_receita` | BOOLEAN | TRUE apenas para purchase |

---

## Tabela Fato

### `fato_evento`
| Coluna | Tipo | Descrição |
|---|---|---|
| `evento_sk` | BIGINT (PK) | Surrogate key |
| `event_id` | VARCHAR(30) | Chave natural do evento |
| `tempo_sk` | INT (FK → dim_tempo) | |
| `produto_sk` | INT (FK → dim_produto) | |
| `usuario_sk` | INT (FK → dim_usuario) | |
| `tipo_evento_sk` | TINYINT (FK → dim_tipo_evento) | |
| `preco_evento` | DECIMAL(10,2) | Preço no momento do evento (pode diferir do catálogo) |
| `converteu` | TINYINT | 1 se purchase, 0 caso contrário |

**Medidas:** `preco_evento` (aditiva), `converteu` (semi-aditiva — soma por usuário faz sentido,
média por período também).

---

## DDL

O DDL completo está em [`docs/modelo-dimensional.sql`](modelo-dimensional.sql).

---

## Consulta analítica

**Pergunta de negócio:** Qual é a taxa de conversão por categoria e por mês nos últimos
três meses, e quais categorias têm crescimento de receita mês a mês?

```sql
SELECT
    p.categoria,
    t.ano,
    t.mes,
    COUNT(*)                                        AS total_eventos,
    SUM(f.converteu)                                AS total_compras,
    ROUND(SUM(f.converteu) * 100.0 / COUNT(*), 2)  AS taxa_conversao_pct,
    SUM(CASE WHEN te.gera_receita THEN f.preco_evento ELSE 0 END) AS receita
FROM fato_evento f
JOIN dim_produto      p  ON f.produto_sk     = p.produto_sk
JOIN dim_tempo        t  ON f.tempo_sk        = t.tempo_sk
JOIN dim_tipo_evento  te ON f.tipo_evento_sk  = te.tipo_evento_sk
WHERE t.data >= CURRENT_DATE - INTERVAL '3' MONTH
GROUP BY p.categoria, t.ano, t.mes
ORDER BY p.categoria, t.ano, t.mes;
```

Esta consulta responde diretamente ao time de negócio: quais categorias convertem mal
(taxa baixa), quais têm receita crescendo e onde investir em otimização de funil.
