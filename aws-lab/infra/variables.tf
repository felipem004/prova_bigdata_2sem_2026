variable "aws_region" {
  description = "Região AWS onde os recursos serão criados (Learner Lab: us-east-1)"
  type        = string
  default     = "us-east-1"
}

variable "bucket_name" {
  description = "Nome do bucket S3 (único globalmente; inclua seu RA para evitar conflito)"
  type        = string
  # Exemplo: "mercadofacil-3225014"
}

variable "lab_role_arn" {
  description = "ARN da LabRole do AWS Academy Learner Lab (ex.: arn:aws:iam::123456789012:role/LabRole)"
  type        = string
}

variable "glue_database_name" {
  description = "Nome do banco no Glue Catalog"
  type        = string
  default     = "mercadofacil"
}

variable "glue_job_name" {
  description = "Nome do Glue Job"
  type        = string
  default     = "mercadofacil-etl"
}

variable "environment" {
  description = "Tag de ambiente"
  type        = string
  default     = "lab"
}
