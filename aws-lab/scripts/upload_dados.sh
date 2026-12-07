#!/usr/bin/env bash
# Faz upload do dataset em escala para o S3 (camada raw).
# Uso: ./aws-lab/scripts/upload_dados.sh <bucket_name> <caminho_local_dos_dados>
# Exemplo: ./aws-lab/scripts/upload_dados.sh mercadofacil-3225014 aws-lab/data/escala

set -euo pipefail

BUCKET="${1:?Informe o nome do bucket como primeiro argumento}"
DADOS="${2:?Informe o caminho local dos dados como segundo argumento}"

echo "Enviando dados de '${DADOS}' para s3://${BUCKET}/raw/ ..."
aws s3 sync "${DADOS}/" "s3://${BUCKET}/raw/" --no-progress

echo "Verificando..."
aws s3 ls "s3://${BUCKET}/raw/" --summarize --human-readable
