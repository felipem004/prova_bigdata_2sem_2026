output "bucket_name" {
  description = "Nome do bucket S3 criado"
  value       = awscc_s3_bucket.dados.id
}

output "bucket_arn" {
  description = "ARN do bucket S3"
  value       = awscc_s3_bucket.dados.arn
}

output "glue_job_name" {
  description = "Nome do Glue Job criado"
  value       = aws_glue_job.etl.name
}

output "glue_crawler_name" {
  description = "Nome do Glue Crawler criado"
  value       = aws_glue_crawler.gold.name
}

output "glue_database_name" {
  description = "Nome do banco no Glue Catalog"
  value       = aws_glue_catalog_database.mercadofacil.name
}

output "glue_script_s3_path" {
  description = "Caminho S3 do script do Glue Job"
  value       = "s3://${awscc_s3_bucket.dados.id}/scripts/mercadofacil_etl.py"
}
