#!/usr/bin/env bash
# Dispara o Glue Job e acompanha até conclusão.
# Uso: ./aws-lab/scripts/run_job.sh <job_name>

set -euo pipefail

JOB_NAME="${1:?Informe o nome do Glue Job como argumento}"

echo "Iniciando job: ${JOB_NAME}"
RUN_ID=$(aws glue start-job-run --job-name "${JOB_NAME}" --query 'JobRunId' --output text)
echo "Job Run ID: ${RUN_ID}"

echo "Aguardando conclusão..."
while true; do
    STATUS=$(aws glue get-job-run \
        --job-name "${JOB_NAME}" \
        --run-id   "${RUN_ID}"   \
        --query    'JobRun.JobRunState' \
        --output text)
    echo "  Status: ${STATUS}"
    case "${STATUS}" in
        SUCCEEDED) echo "Job concluído com SUCCEEDED."; break ;;
        FAILED|STOPPED|ERROR|TIMEOUT)
            echo "ERRO: Job terminou com status ${STATUS}."
            exit 1
            ;;
    esac
    sleep 15
done
