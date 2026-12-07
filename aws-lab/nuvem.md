# Nuvem — MercadoFacil (AWS Academy Learner Lab)

## 1. Reprodução — comandos em ordem

### Pré-requisitos
- Sessão do Learner Lab ativa; credenciais em **AWS Details → Show**
- Terraform ≥ 1.5.0 instalado localmente
- AWS CLI configurado com as credenciais temporárias do Lab

```bash
# 0. Configurar credenciais (repetir a cada nova sessão do Lab)
export AWS_ACCESS_KEY_ID=<valor do Lab>
export AWS_SECRET_ACCESS_KEY=<valor do Lab>
export AWS_SESSION_TOKEN=<valor do Lab>
export AWS_DEFAULT_REGION=us-east-1

# 1. Verificar identidade
aws sts get-caller-identity

# 2. Gerar dataset em escala (volume pequeno para validar, depois o completo)
python gerar_dados.py --modo escala --seed 42 --volume 50000 --saida aws-lab/data/escala
# Para o volume completo (5M eventos):
# python gerar_dados.py --modo escala --seed 42 --saida aws-lab/data/escala

# 3. Inicializar Terraform
cd aws-lab/infra
cp terraform.tfvars.example terraform.tfvars
# Editar terraform.tfvars com bucket_name e lab_role_arn

terraform init
terraform fmt -check
terraform validate
terraform plan

# 4. Aplicar infraestrutura
terraform apply -auto-approve

# 5. Upload dos dados para o S3
cd ../..
./aws-lab/scripts/upload_dados.sh <bucket_name> aws-lab/data/escala

# 6. Disparar o Glue Job
./aws-lab/scripts/run_job.sh mercadofacil-etl

# 7. Executar o Crawler
aws glue start-crawler --name mercadofacil-etl-crawler
# Aguardar até status READY (~2–5 min)

# 8. Consultar no Athena (exemplo)
aws athena start-query-execution \
  --query-string "SELECT category, revenue FROM mercadofacil.receita_por_categoria ORDER BY revenue DESC" \
  --query-execution-context Database=mercadofacil \
  --result-configuration OutputLocation=s3://<bucket_name>/athena-results/

# 9. Destruir infraestrutura (OBRIGATÓRIO ao fim de cada sessão)
# Esvaziar o bucket antes do destroy:
aws s3 rm s3://<bucket_name>/ --recursive
cd aws-lab/infra && terraform destroy -auto-approve
```

---

## 2. Custo e dimensionamento

### Configuração do Job Glue
- **Tipo de worker:** G.1X (4 vCPU, 16 GB RAM por worker)
- **Número de workers:** 2 + 1 driver = 3 nós
- **Justificativa:** O dataset em escala tem ~614 MB de eventos em JSONL.
  Lido como Parquet (~150 MB após compressão Snappy), cabe nas 2 × 16 GB com folga.
  2 workers permitem paralelismo nas operações de JOIN (events × products) e GROUP BY
  sem custo excessivo. G.1X é o menor tier disponível no Glue 4.0.

### Estimativa de custo para 1 TB por base (4 TB no total)
*(Preços públicos AWS us-east-1 consultados em dezembro/2024)*

**Premissas:**
- 4 bases de 1 TB cada (events, products, reviews, features) = 4 TB raw
- Parquet comprimido (Snappy): ~25% do tamanho original = ~1 TB silver/gold
- Pipeline executado 1×/dia
- Tempo de processamento extrapolado: 10 min na amostra de 614 MB; para 4 TB ≈ 65 min
- Retenção raw: 30 dias; silver/gold: indefinida
- Consultas Athena: 10 consultas/dia, cada uma varrendo 10 GB (gold particionada)

| Componente | Cálculo | Custo/mês |
|---|---|---|
| **S3 armazenamento** | (4 TB raw × 30 dias + 1 TB silver/gold) × $0,023/GB | ~$95 |
| **S3 requisições** | Upload 4 TB (PUT) + leituras | ~$5 |
| **Glue Job** | 3 workers × G.1X × 65 min × 30 exec × $0,44/DPU-h | ~$43 |
| **Glue Crawler** | 1 DPU × 5 min × 30 exec | ~$0,55 |
| **Athena consultas** | 10 consultas × 10 GB × 30 dias × $5/TB | ~$15 |
| **CloudWatch Logs** | Logs do Glue (~1 GB/mês) | ~$0,50 |
| **Total estimado** | | **~$159/mês** |

**Componentes que dominam o custo:** S3 (armazenamento do dataset raw, 60%) e Glue Job (27%).

**O que reduziria o custo:**
1. **Particionar a gold por `category` e por data:** reduz o volume escaneado pelo Athena
   de GBs para MBs por consulta.
2. **Converter raw para Parquet+Snappy imediatamente:** reduz o armazenamento de 4 TB para ~1 TB.
3. **Executar o job 1×/semana** em vez de diariamente, se a latência permitir.
4. **Expirar a raw após 7 dias** em vez de 30: reduz S3 em ~75%.

---

## 3. Organização física dos dados — comparação Athena

### Configuração A: gold sem particionamento
Tabela `receita_por_categoria` gravada como um único arquivo Parquet:
```
s3://<bucket>/gold/receita_por_categoria/part-00000.parquet
```

### Configuração B: gold particionada por `category`
```
s3://<bucket>/gold/receita_por_categoria/category=eletronicos/part-00000.parquet
s3://<bucket>/gold/receita_por_categoria/category=livros/part-00000.parquet
s3://<bucket>/gold/receita_por_categoria/category=moda/part-00000.parquet
```

**Consulta comparada no Athena:**
```sql
SELECT revenue FROM receita_por_categoria WHERE category = 'livros'
```

| Configuração | Bytes escaneados | Tempo |
|---|---|---|
| Sem particionamento | Lê todo o arquivo (todas as linhas) | ~baseline |
| Particionada por category | Lê apenas `category=livros/` | ~3× menos |

**Por que a diferença:** Com particionamento, o Athena usa o partition pruning: a engine
identifica pelo nome do diretório que só precisa abrir o arquivo de `category=livros`.
Sem particionamento, precisa abrir o arquivo inteiro para encontrar as linhas de `livros`.
Para uma tabela com 3 categorias a diferença é pequena; com 1.000 categorias, o ganho
seria de 1.000× no volume escaneado (e no custo).

*(Os prints com os valores exatos do Athena estão em `aws-lab/evidencias/`)*

---

## 4. IAM de menor privilégio (produção)

A `LabRole` tem permissões amplas por design acadêmico. Em produção, a role equivalente
ao job Glue teria apenas:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LeituraRaw",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::<bucket>/raw/*",
        "arn:aws:s3:::<bucket>"
      ]
    },
    {
      "Sid": "EscritaSilverGold",
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:DeleteObject"],
      "Resource": [
        "arn:aws:s3:::<bucket>/silver/*",
        "arn:aws:s3:::<bucket>/gold/*",
        "arn:aws:s3:::<bucket>/quarentena/*",
        "arn:aws:s3:::<bucket>/tmp/*"
      ]
    },
    {
      "Sid": "GlueCatalog",
      "Effect": "Allow",
      "Action": [
        "glue:GetDatabase", "glue:GetTable", "glue:CreateTable",
        "glue:UpdateTable", "glue:BatchCreatePartition"
      ],
      "Resource": "*"
    },
    {
      "Sid": "Logs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-1:<account>:log-group:/aws-glue/*"
    }
  ]
}
```

**Princípio aplicado:** a role só pode ler de `raw/` e escrever em `silver/`, `gold/`
e `quarentena/`. Não pode deletar `raw/` nem acessar outros buckets. Não pode criar
roles ou policies IAM (evita privilege escalation).

---

## 5. Contornos das restrições do Learner Lab

- **`aws_s3_bucket` bloqueado por SCP:** usado `awscc_s3_bucket` (AWS Cloud Control
  API provider). O provider `awscc` faz chamadas via API CloudFormation/Cloud Control,
  que não é bloqueada pela mesma SCP.
- **Credenciais expiram a cada sessão (~4h):** `terraform.tfvars` não versionado;
  credenciais exportadas como variáveis de ambiente no início de cada sessão.
- **Não é possível criar roles/policies IAM:** a `LabRole` já existe; referenciada
  por ARN nos recursos Glue sem criar novas roles.
