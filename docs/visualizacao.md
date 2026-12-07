# Visualização — MercadoFacil

Todos os gráficos foram gerados a partir das saídas dos estágios `dw` e `viz`
sobre a amostra seed 42, usando matplotlib.

---

## Gráfico 1 — Receita por categoria

**Pergunta de negócio:** Qual categoria gerou mais receita com compras na amostra?

![Receita por categoria](img/receita_por_categoria.png)

**Leitura:** A categoria `livros` lidera com R$ 885,52 (48,76% do total),
seguida de `eletronicos` com R$ 679,58 (37,42%) e `moda` com R$ 251,16 (13,83%).
A diferença entre `livros` e `moda` é de 3,5×, indicando concentração de receita
nas duas primeiras categorias.

**Justificativa do tipo:** Barras horizontais são ideais para comparar valores entre
categorias com rótulos textuais. A orientação horizontal facilita a leitura dos
nomes das categorias e permite comparação direta pelo comprimento das barras.
Não usamos linha ou dispersão porque as categorias são nominais, sem ordenação natural.

---

## Gráfico 2 — Participação percentual na receita total

**Pergunta de negócio:** Como o total de receita se divide entre as categorias?
Qual delas domina?

![Participação na receita](img/participacao_receita.png)

**Leitura:** `livros` ocupa quase metade do bolo de receita (48,76%), `eletronicos`
mais de um terço (37,42%) e `moda` pouco mais de um oitavo (13,83%). A concentração
em duas categorias (~86% juntas) é um risco de portfólio: uma queda de demanda em
`livros` ou `eletronicos` impacta fortemente o faturamento total.

**Justificativa do tipo:** Gráfico de pizza é adequado quando o objetivo é mostrar
a composição percentual de um todo com poucas fatias (≤ 5). Com três categorias,
a comparação de proporções é imediata. O explode sutil na categoria líder destaca
a fatia principal sem distorcer a percepção. Para mais de 5 categorias, um gráfico
de barras empilhadas 100% seria preferível.

---

## Gráfico 3 (bônus) — Distribuição de sentimento nos reviews

**Pergunta de negócio:** O feedback dos clientes tende ao positivo ou ao negativo?

![Sentimento dos reviews](img/sentimento_reviews.png)

**Leitura:** De 15 reviews na amostra, 10 (67%) foram classificados como negativos,
3 (20%) como neutros e apenas 2 (13%) como positivos. A proporção elevada de negativos
é consistente com o padrão observado em reviews de e-commerce, onde clientes
insatisfeitos têm mais motivação para registrar opinião. As limitações do léxico
simples (seção Análise) podem inflar a contagem de negativos.

**Justificativa do tipo:** Barras verticais funcionam bem para comparar contagens
em categorias ordenadas (neg → neu → pos). A ordenação por polaridade cria um eixo
semântico de negativo a positivo, tornando a tendência imediata.
