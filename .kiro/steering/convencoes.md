---
inclusion: always
---

# Convenções do repositório

Guia de referência para quem trabalha neste repositório (pessoas e ferramentas).

## Idioma e estilo

- Documentação, mensagens de log e comentários em português do Brasil.
- Python 3.10+, PEP 8, nomes em `snake_case`, *type hints* em funções públicas.
- Caminhos relativos à raiz do repositório; nada de caminhos absolutos da máquina.
- Segredos só em variáveis de ambiente ou `.env` não versionado.

## Arquivos de referência

- `data/amostra/` e `gerar_dados.py` são material de referência fixo. Não devem ser
  alterados, reformatados nem regenerados.
- `entrega/` segue o modelo de `entrega/README.md`.

## Contexto acadêmico e atendimento

Este repositório é um projeto para entrega de uma prova da matéria de Big Data.

## Commits

- Mensagens curtas no imperativo, em português (`Adiciona leitura dos lotes`).
- Commits pequenos e frequentes ao longo do trabalho.
