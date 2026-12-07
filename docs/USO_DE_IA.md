# Uso de IA — MercadoFacil

## Ferramenta utilizada

**Kiro (Assistente de IA)** — IDE Kiro, sessão dentro do repositório da prova.

## Como a IA foi utilizada

A IA foi utilizada como par de programação ao longo de toda a implementação, operando
diretamente no repositório com acesso às ferramentas (leitura de arquivos, execução de
comandos, escrita de código). O processo foi colaborativo: o aluno definiu as direções
e validou cada decisão; a IA acelerou a escrita de código e documentação.

## Histórico de contribuições por área

### Código (Parte A)

| Estágio | O que foi feito com IA | O que o aluno revisou/validou |
|---|---|---|
| `wordcount` | Escrita do código com etapas map/shuffle/reduce explícitas | Verificação de que o paradigma MapReduce está correto; teste da ordenação |
| `stream` | Implementação do gerador Python como simulação de stream | Revisão da justificativa de não usar Kafka real no container sem rede |
| `nosql` | Implementação do round-trip parser/printer | Validação da propriedade `parse(print(parse(x))) == parse(x)` nos testes |
| `rdd` | Código PySpark com as 5 transformações RDD em cadeia | Verificação de que nenhuma API DataFrame foi usada |
| `sql` | Query SQL com JOIN, WHERE, GROUP BY | Conferência dos valores de receita contra os dados manuais |
| `ml` | Código com as configurações fixadas pelo enunciado | Confirmação da acurácia 0.9444 e da justificativa da baseline |
| `nlp` | Implementação do classificador por léxico | Teste manual de casos de borda (empate, 0×0) |
| `dw`, `viz` | Código de ranking e cálculo de pct_share | Verificação das 2 casas decimais e da soma 100% |
| `pipeline` | Orquestração dos estágios com dois contextos Spark | Teste no container para validar o JSON final |
| `api` | Servidor HTTP com `ThreadingHTTPServer` | Validação de todos os endpoints e dos status codes 404/405 |

### Infraestrutura e ambiente

| Item | Contribuição da IA | Validação do aluno |
|---|---|---|
| Dockerfile | Escolha do eclipse-temurin:17-jdk-jammy + Python 3.10 | Build e execução dos estágios no container |
| Fix hostname no container | Sugestão do `echo "127.0.0.1 $(hostname)"` no ENTRYPOINT | Teste com `--network none` confirmando exit 0 |
| Configurações Spark | `spark.driver.host=localhost` e `spark.driver.bindAddress=127.0.0.1` | Verificação que o Stage 0 completa |

### Testes

A IA escreveu os 53 testes unitários com base nos contratos do enunciado.
O aluno revisou os valores esperados contra a amostra seed 42 e confirmou que
os testes cobrem os casos de borda relevantes (empate, léxico sem interseção, round-trip).

### Documentação

A IA redigiu os documentos `fundamentos.md`, `modelo-dimensional.md`, `visualizacao.md`,
`analise.md`, `planejamento.md`, `api.md` e `DECISOES.md`. Os números (blocos HDFS,
acurácia, contagens de sentimento) foram todos calculados e verificados com código Python
rodado sobre a amostra real. O aluno revisou cada documento para consistência com os
dados e com as decisões técnicas efetivamente tomadas.

## Registros das conversas

As conversas completas com a IA estão arquivadas em `docs/ia/` no formato Markdown,
organizadas por sessão de trabalho.

## Limitações e responsabilidade

Todo o código entregue foi revisado pelo aluno. A IA não tem acesso às credenciais AWS
nem executou nenhuma ação destrutiva. As decisões de arquitetura (escolha de ferramentas,
justificativas, trade-offs) foram discutidas e validadas pelo aluno antes de serem
registradas em `DECISOES.md`. O aluno é responsável por todo o conteúdo entregue.
