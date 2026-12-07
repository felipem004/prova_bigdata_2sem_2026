# Análise — MercadoFacil

## 1. Resultados na amostra (seed 42)

### Pipeline integrado

| Chave | Valor |
|---|---|
| `event_counts` | `{"add_to_cart": 14, "purchase": 6, "view": 40}` |
| `products_por_categoria` | `{"eletronicos": 4, "livros": 3, "moda": 3}` |
| `usuarios_com_receita` | `6` |
| `categorias_ranqueadas` | `["livros", "eletronicos", "moda"]` |
| `top_category` | `"livros"` |
| `ml_accuracy` | `0.9444` |
| `sentiment_counts` | `{"neg": 10, "neu": 3, "pos": 2}` |

### Funil de conversão

A amostra tem 60 eventos: 40 views (66,7%), 14 add_to_cart (23,3%) e 6 purchases (10%).
A taxa de conversão view→compra é de **10%**, acima da média do e-commerce real (~2–3%),
o que é esperado em uma amostra gerada com distribuição controlada.

### Receita

| Categoria | Receita (R$) | % do total |
|---|---|---|
| livros | 885,52 | 48,76% |
| eletronicos | 679,58 | 37,42% |
| moda | 251,16 | 13,83% |

---

## 2. Por que `event_type_idx` não pode ser usada como feature

`event_type_idx` é a **codificação numérica de `event_type`** — um índice que mapeia
`view=0`, `add_to_cart=1`, `purchase=2` (ou similar). O rótulo `converteu` é definido
como `1` se `event_type == 'purchase'`, e `0` caso contrário.

Usar `event_type_idx` como feature é **data leakage** (vazamento de dados): a feature
contém diretamente a informação do rótulo. Um evento com `event_type_idx == 2`
(purchase) terá sempre `converteu = 1`; os outros sempre terão `converteu = 0`.
O modelo aprenderia essa regra determinística e reportaria 100% de acurácia — mas
essa acurácia seria ilusória: em produção, `event_type` não está disponível antes de
o usuário comprar (queremos prever se ele vai comprar, não confirmar que comprou).

O objetivo do modelo é prever a conversão **antes do evento ocorrer**, usando features
que descrevem o contexto: preço do produto (`price`), razão preço/referência
(`price_ratio`) e perfil do usuário (`user_bucket`). A `event_type_idx` só existe
após o evento — incluí-la seria treinar em resposta, não em sinal preditivo.

---

## 3. Avaliação crítica do modelo de ML

### Resultado
Acurácia de **0,9444** no conjunto de teste (18 amostras, hold-out 30%).

### Linha de base escolhida: classificador majoritário (*dummy*)

A classe majoritária na amostra é `converteu=0` (54 de 60 eventos = 90%). Um
classificador que prevê sempre 0 acertaria 90% das vezes sem aprender nada.
A acurácia do `DecisionTreeClassifier` (94,44%) supera essa linha de base em
**4,44 pontos percentuais**, o que indica que o modelo aprende algo real — mas
a margem é pequena dado o desbalanceamento de classes (10:1).

**Por que o classificador majoritário é a linha de base correta:** é o mais simples
possível, não usa nenhuma feature, e qualquer modelo que não o supere não justifica
sua complexidade. Métricas mais informativas para dados desbalanceados seriam
precisão, recall e F1 para a classe positiva (`converteu=1`), que o enunciado não
exige mas que seriam indispensáveis em produção.

### Limitações

1. **Conjunto muito pequeno (60 amostras):** 42 de treino e 18 de teste. O resultado
   é pouco confiável — um único erro muda a acurácia em ~5,6 pp. Com o dataset em
   escala (5M eventos), a estimativa seria muito mais estável.
2. **Desbalanceamento de classes:** apenas 10% das amostras são positivas. Uma
   `DecisionTree` sem `class_weight` tende a viesar para a classe majoritária.
   Em escala, `class_weight='balanced'` ou oversampling (SMOTE) seria necessário.
3. **Árvore sem profundidade limitada:** pode fazer overfitting nos 42 exemplos de
   treino. Com mais dados, poda via `max_depth` ou cross-validation seria essencial.

---

## 4. Sentimento vs. rating

| Sentimento (léxico) | Reviews | Rating médio observado |
|---|---|---|
| neg | 10 | ~1,5 (reviews 0,3,4,5,7,8,9,11,12,13 têm rating 1 ou 2) |
| neu | 3 | ~3,0 |
| pos | 2 | ~4,5 |

A correlação entre sentimento calculado e rating é **positiva e esperada**: reviews
com tokens negativos predominantes têm ratings baixos; reviews positivos têm ratings
altos. Isso valida parcialmente o léxico.

Exceção: `rev-000000000003` tem texto "pessimo quebrou rapido nao recomendo" (5 tokens
negativos, 0 positivos → `neg`) e rating 2. O léxico detectou corretamente.
Mas `rev-000000000001` ("razoavel cumpre o basico sem surpresas", 0 tokens de qualquer
léxico → `neu`) tem rating 3, o que é consistente.

---

## 5. Limitações do léxico e o que melhoraria

### Limitações

1. **Léxico fixo e pequeno:** 23 palavras ao total. Tokens como "cumpre", "barato",
   "atrasou", "quebrado" não são capturados.
2. **Sem negação:** "não recomendo" é classificado como `neg` apenas porque "nao"
   está no léxico negativo — por acaso correto, mas "nao excelente" seria classificado
   como neutro (empate 1 × 1).
3. **Sem contexto:** "perda de dinheiro" tem apenas "perda" como negativo; "dinheiro"
   não contribui, subestimando a intensidade.
4. **Sem stemming/lematização:** "ótima" (com acento) não é capturado por "otima"
   (sem acento). Textos com maiúsculas também falhariam.

### O que melhoraria

1. **Expandir o léxico** com SentiLex-PT ou OpLexicon (recursos abertos para português).
2. **Adicionar regras de negação:** se "nao" precede um token positivo, inverte a polaridade.
3. **Normalizar o texto:** `unidecode` para remover acentos e `lower()` para caixa baixa.
4. **Modelo supervisionado:** com os ratings como rótulo, treinar um classificador de
   texto (TF-IDF + logistic regression, ou BERT para português) que aprenderia os padrões
   do domínio MercadoFacil especificamente.
