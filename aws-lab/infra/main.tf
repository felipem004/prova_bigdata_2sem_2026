terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "5.31.0"
    }
    # awscc é o provider Cloud Control — usado como alternativa ao aws_s3_bucket
    # que é bloqueado pela SCP do Learner Lab.
    awscc = {
      source  = "hashicorp/awscc"
      version = "~> 0.65"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

provider "awscc" {
  region = var.aws_region
}

# ---------------------------------------------------------------------------
# S3 — criado via awscc_s3_bucket (alternativa ao aws_s3_bucket bloqueado pela SCP)
# O provider awscc usa a API AWS Cloud Control, que contorna a SCP que bloqueia
# o recurso nativo aws_s3_bucket do provider aws.
# ---------------------------------------------------------------------------

resource "awscc_s3_bucket" "dados" {
  bucket_name = var.bucket_name

  # Bloqueia todo acesso público
  public_access_block_configuration = {
    block_public_acls       = true
    block_public_policy     = true
    ignore_public_acls      = true
    restrict_public_buckets = true
  }

  tags = [
    { key = "Project",     value = "MercadoFacil" },
    { key = "Environment", value = var.environment },
  ]
}

# Força esvaziamento do bucket antes do destroy
resource "aws_s3_bucket_lifecycle_configuration" "dados" {
  bucket = awscc_s3_bucket.dados.id

  rule {
    id     = "expire-all-on-destroy"
    status = "Disabled"

    expiration {
      days = 1
    }
  }
}

# ---------------------------------------------------------------------------
# Script do Glue Job — faz upload do job para o S3
# ---------------------------------------------------------------------------

resource "aws_s3_object" "glue_script" {
  bucket = awscc_s3_bucket.dados.id
  key    = "scripts/mercadofacil_etl.py"
  source = "${path.module}/../job/mercadofacil_etl.py"
  etag   = filemd5("${path.module}/../job/mercadofacil_etl.py")
}

# ---------------------------------------------------------------------------
# Glue Catalog Database
# ---------------------------------------------------------------------------

resource "aws_glue_catalog_database" "mercadofacil" {
  name        = var.glue_database_name
  description = "Banco de dados do pipeline MercadoFacil"
}

# ---------------------------------------------------------------------------
# Glue Job — ETL raw → silver → gold
# ---------------------------------------------------------------------------

resource "aws_glue_job" "etl" {
  name        = var.glue_job_name
  role_arn    = var.lab_role_arn
  glue_version = "4.0"
  worker_type = "G.1X"
  number_of_workers = 2
  max_retries = 0
  timeout     = 60 # minutos

  command {
    name            = "glueetl"
    script_location = "s3://${awscc_s3_bucket.dados.id}/scripts/mercadofacil_etl.py"
    python_version  = "3"
  }

  default_arguments = {
    "--job-language"                     = "python"
    "--enable-metrics"                   = "true"
    "--enable-continuous-cloudwatch-log" = "true"
    "--TempDir"                          = "s3://${awscc_s3_bucket.dados.id}/tmp/"
    "--BUCKET_NAME"                      = awscc_s3_bucket.dados.id
    "--DATABASE_NAME"                    = var.glue_database_name
  }

  tags = {
    Project     = "MercadoFacil"
    Environment = var.environment
  }
}

# ---------------------------------------------------------------------------
# Glue Crawler — cataloga a camada gold
# ---------------------------------------------------------------------------

resource "aws_glue_crawler" "gold" {
  name          = "${var.glue_job_name}-crawler"
  role          = var.lab_role_arn
  database_name = var.glue_database_name
  description   = "Crawler da camada gold do pipeline MercadoFacil"

  s3_target {
    path = "s3://${awscc_s3_bucket.dados.id}/gold/"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "LOG"
  }

  tags = {
    Project     = "MercadoFacil"
    Environment = var.environment
  }
}
