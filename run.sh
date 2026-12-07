#!/usr/bin/env bash
# Interface de Execução da Prova Final de Big Data - MercadoFacil
# Uso: ./run.sh <estagio> --input <caminho> --output <arquivo> [--port <porta>]
set -euo pipefail

# Resolve o diretório raiz do repositório (funciona de qualquer diretório)
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE="${1:-}"

if [[ -z "$STAGE" ]]; then
    echo "Erro: estágio não informado." >&2
    echo "Uso: $0 <estagio> --input <caminho> [--output <arquivo>] [--port <porta>]" >&2
    exit 1
fi

# Parse dos argumentos restantes
INPUT=""
OUTPUT=""
PORT="8000"
shift

while [[ $# -gt 0 ]]; do
    case "$1" in
        --input)  INPUT="$2";  shift 2 ;;
        --output) OUTPUT="$2"; shift 2 ;;
        --port)   PORT="$2";   shift 2 ;;
        *) echo "Argumento desconhecido: $1" >&2; exit 1 ;;
    esac
done

# Valida entrada (exceto api que pode não ter --output)
if [[ -z "$INPUT" ]]; then
    echo "Erro: --input é obrigatório." >&2
    exit 1
fi

if [[ ! -e "$INPUT" ]]; then
    echo "Erro: entrada não encontrada: $INPUT" >&2
    exit 1
fi

# Estágios que exigem --output
STAGES_WITH_OUTPUT="wordcount stream nosql rdd sql ml nlp dw viz pipeline"

if [[ " $STAGES_WITH_OUTPUT " == *" $STAGE "* ]] && [[ -z "$OUTPUT" ]]; then
    echo "Erro: --output é obrigatório para o estágio '$STAGE'." >&2
    exit 1
fi

# Despacha para o módulo Python correspondente
case "$STAGE" in
    wordcount) python3 "$REPO_ROOT/src/wordcount.py"  --input "$INPUT" --output "$OUTPUT" ;;
    stream)    python3 "$REPO_ROOT/src/stream.py"     --input "$INPUT" --output "$OUTPUT" ;;
    nosql)     python3 "$REPO_ROOT/src/nosql.py"      --input "$INPUT" --output "$OUTPUT" ;;
    rdd)       python3 "$REPO_ROOT/src/rdd.py"        --input "$INPUT" --output "$OUTPUT" ;;
    sql)       python3 "$REPO_ROOT/src/sql.py"        --input "$INPUT" --output "$OUTPUT" ;;
    ml)        python3 "$REPO_ROOT/src/ml.py"         --input "$INPUT" --output "$OUTPUT" ;;
    nlp)       python3 "$REPO_ROOT/src/nlp.py"        --input "$INPUT" --output "$OUTPUT" ;;
    dw)        python3 "$REPO_ROOT/src/dw.py"         --input "$INPUT" --output "$OUTPUT" ;;
    viz)       python3 "$REPO_ROOT/src/viz.py"        --input "$INPUT" --output "$OUTPUT" ;;
    pipeline)  python3 "$REPO_ROOT/src/pipeline.py"   --input "$INPUT" --output "$OUTPUT" ;;
    api)       python3 "$REPO_ROOT/src/api.py"        --input "$INPUT" --port  "$PORT"   ;;
    *)
        echo "Erro: estágio desconhecido: '$STAGE'" >&2
        echo "Estágios válidos: wordcount stream nosql rdd sql ml nlp dw viz pipeline api" >&2
        exit 1
        ;;
esac
