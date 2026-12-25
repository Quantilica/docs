---
title: pncp-fetcher — Contratações e contratos do PNCP
description: Coleta as contratações e os contratos do Portal Nacional de Contratações Públicas, uma janela diária por vez, e converte para o lake Hive em Parquet.
---

# `pncp-fetcher`

O `pncp-fetcher` coleta as contratações e os contratos publicados no Portal Nacional de Contratações Públicas (PNCP), mantido pelo Ministério da Gestão e da Inovação em Serviços Públicos, e converte os arquivos para o lake Hive em Parquet.

| | |
|---|---|
| **Fonte** | API REST de consulta do PNCP (`pncp.gov.br/api/consulta`), sem autenticação, endpoints `/atualizacao` |
| **Formato** | JSON paginado, gravado como JSONL com gzip (um registro por linha, como a API o devolveu) |
| **Organização** | 2 grupos, um por dataset: `contratacoes` e `contratos`; cada dia é uma janela, de 2023 em diante |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install pncp --extra analysis

# Ou como biblioteca no seu projeto
uv add 'pncp-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica pncp sync -o ./data/pncp
```

O `sync` baixa as janelas dos últimos 7 dias fechados (até ontem, pelo horário de Brasília), para os dois datasets.

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica pncp list` | Lista as janelas diárias (uma por dia e por dataset, de 2023 até ontem) |
| `quantilica pncp check` | Mostra, sem requisição, o que o `sync` pediria |
| `quantilica pncp sync` | Baixa as janelas dos últimos dias fechados. Padrão de saída: `/data/pncp` |
| `quantilica pncp backfill --desde AAAA-MM-DD` | Carga histórica explícita e retomável, de 2023 em diante; nunca roda dentro do `sync` |
| `quantilica pncp convert <entrada> <lake>` | Converte o acervo bruto para o lake Hive |

## Conjuntos

| Grupo | O que é |
|---|---|
| `contratacoes` | Contratações (licitações, dispensas, inexigibilidades e demais modalidades de 1 a 15) atualizadas em cada dia |
| `contratos` | Contratos, empenhos e demais instrumentos atualizados em cada dia |

Os arquivos baixados ficam em `<saida>/<dataset>/<dataset>_AAAA-MM-DD@AAAAMMDD.jsonl.gz`.

## Como a coleta funciona

- **Janela por dia de atualização.** A API devolve os registros cuja última atualização caiu no dia. Um registro alterado sai da janela anterior e entra na do dia da alteração, então a união das janelas tem a versão mais recente de todo registro que mudou, de qualquer idade.
- **Dia aberto não é coletado.** O `sync` vai até ontem. Um dia é conferido de novo no dia seguinte, no máximo uma vez a cada 20 horas, para pegar o que chegou atrasado, e depois disso a janela está fechada.
- **Versão nova só se o dado mudou.** A conferência que traz o mesmo conteúdo só anota a data no manifesto; conteúdo diferente vira uma versão nova ao lado da anterior, e o lake lê a mais nova.
- **Checkpoint por página.** Uma janela interrompida recomeça da página em que parou, e só é dada como completa quando os registros lidos fecham com o total que a API informa.
- **Ritmo.** Uma requisição por vez, a cada 3 segundos. A API não declara limite de taxa: quando responde `429`, o coletor pausa o host por 60 segundos, dobrando até 300.

| Variável | Padrão | Para quê |
|---|---|---|
| `PNCP_INTERVALO` | `3.0` | Segundos entre requisições (mínimo 0,5) |
| `PNCP_JANELA_DIAS` | `7` | Dias fechados, até ontem, que o `sync` percorre |
| `PNCP_REVISAR_DIAS` | `1` | Revisitas de cada janela depois da primeira coleta (0 coleta uma vez) |
| `PNCP_MODALIDADES` | `1,2,...,15` | Modalidades de contratação consultadas |

## Particionamento no lake

Os dois datasets são particionados por `ano` e `mes` do dia da janela, e tipados por contrato de colunas (66 colunas em `contratacoes`, 70 em `contratos`): valores em reais em `decimal(20,4)`, instantes em `timestamp`, datas em `date`, e códigos, CNPJ e CPF como texto. A chave é `numero_controle_pncp` mais `data_hora_atualizacao_global`.

## Política de frescor

**F3 (`REMOTE_ONLY`)**: a API não manda `ETag` nem `Last-Modified`, então o frescor é decidido por janela: uma janela fechada nunca é pedida de novo.

## Limitações conhecidas

- Cada registro aparece no lake uma vez por janela em que foi lido; a versão vigente é a de maior `data_hora_atualizacao_global` para cada `numero_controle_pncp`.
- Um registro excluído na fonte simplesmente deixa de aparecer, e a coleta não o apaga do bruto.
- Em `contratos`, fornecedores e subcontratadas pessoa física trazem CPF e nome como a fonte os publica; o lake guarda esses campos sem máscara, e o tratamento de exibição é de quem usa o dado.
- Fora desta versão: itens e resultados de cada compra, atas de registro de preços, plano de contratações anual e os anos de 2021 e 2022.

## Documentação dos dados

O que cada dataset contém, as variáveis, o esquema do lake e os cuidados de uso estão nas páginas de dados do coletor, importadas da última versão publicada.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/pncp-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/pncp-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
