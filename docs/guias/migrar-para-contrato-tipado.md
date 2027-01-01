---
title: Migrar para contrato tipado
description: Como adotar o contrato de colunas tipado num dataset já convertido, do rascunho de quantilica lake propor-contrato à reconstrução da fonte.
---

# Migrar para contrato tipado

Um dataset convertido **sem** contrato tipado (só com `required`/`rename` da spec, ou como texto) pode ganhar o contrato de colunas depois que o lake já existe. O comando `quantilica lake propor-contrato` rascunha esse contrato a partir do Parquet vigente; este guia é o caminho completo do rascunho à reconstrução da fonte.

```mermaid
flowchart TD
    A["lake propor-contrato<br/>(só lê o lake)"] --> B["Revisar o rascunho<br/># REVISAR, sentinelas, nomes"]
    B --> C["Promover ao pacote do fetcher<br/>contratos id.columns.toml<br/>+ mapa de renomeação"]
    C --> D["Documentar<br/>docs variaveis + docs schema + docs check"]
    D --> E["Reconstruir a fonte inteira<br/>nunca --force por cima"]
    E --> F["Auditar<br/>lake audit --colunas --dominios"]
```

## 1. Gerar o rascunho

```bash
quantilica lake propor-contrato datasus --dataset sim-do
# gera contratos-propostos/sim-do.columns.toml
#   e contratos-propostos/sim-do.renomeacoes.json
```

Para cada dataset, o comando lê o rodapé e uma amostra (padrão: 50.000 linhas) do Parquet **mais recente** e propõe, por coluna: o nome conformado (glossário do lake ou snake_case ASCII), o tipo e o formato de leitura do texto. Cada decisão vem justificada num comentário TOML e cada dúvida marcada com `# REVISAR`. Arquivo grande nunca é lido inteiro (`--maior-arquivo-mb`, padrão 256: só row groups que caibam, ou só o rodapé). O lake não é alterado; `--out` nunca pode ficar dentro dele.

O que o rascunho **não** decide por você:

| Decisão | Por quê é humana |
|---|---|
| Nomes descritivos finais | A proposta usa o glossário ou normaliza o nome atual; “quase certo” não é o nome do conceito |
| Sentinelas com significado | `x`, `*`, `-9999` podem ser legenda ou código de domínio, não nulo — virar `null` perderia a informação |
| `descricao`/`unidade` | Texto editorial do contrato; alimenta a documentação dos dados |
| `formato` em coluna ambígua | Mesma classe das dúvidas `# REVISAR`: formato é decisão registrada, não chute (`hh` num `16`, ano de 2 dígitos sem pivô medido) |

## 2. Revisar e promover

1. Resolva todos os `# REVISAR` — um rascunho com dúvida aberta não entra no pacote.
2. Confira tipos contra as regras por categoria da norma (código é `string`, quantia é `decimal(p,s)`, contagem é `int32`) e os formatos contra amostras reais da coluna, incluindo os valores que **falham** (eles contam em `cast_nulls`; se passarem do `max_invalid_frac`, a reconversão vai recusar arquivo — ajuste formato ou tolerância **com medição**, não no escuro).
3. Mova o arquivo para o pacote: `src/<pacote>/contratos/<dataset_id>.columns.toml`. O mapa `<dataset_id>.renomeacoes.json` registra a ponte nome-antigo → nome-novo para a revisão e para os consumidores.
4. Ligue na spec: `contract=contrato("<dataset_id>")` com `load_packaged_contract` (ver [Criar um coletor novo](novo-fetcher.md#6-o-lake-lakepy) e [Contratos de dados](../conceitos/contratos-de-dados.md)).

## 3. Documentar antes de reconstruir

```bash
quantilica docs variaveis .          # tabela "Variáveis" sai do contrato
quantilica docs schema <fonte> --lake /dados/lake --out docs/datasets
quantilica docs check .
```

`docs variaveis` regenera a tabela do contrato; `docs schema` grava o `<id>.schema.json` de referência **do lake atual** — rode-o de novo *depois* da reconstrução, quando o schema físico for o novo. O passo a passo completo está em [Documentar os dados](documentar-dados.md).

## 4. Reconstruir a fonte (nunca `--force` por cima)

Renomear ou retipar coluna muda o schema físico. Reconverter por cima do lake existente mistura, por `union_by_name`, coluna de nome antigo e novo no mesmo dataset (cada uma nula onde a outra tem valor). A norma manda reconstruir a fonte por inteiro:

1. Apague os Parquets do dataset (a reconstrução os regenera do bruto; o descarte é explícito porque, numa troca de layout, quase tudo é obsoleto).
2. Reconverta do bruto com o contrato novo na spec.
3. Confira o rodapé: `quantilica.contract.sha256` novo, `cast_nulls`/`cast_report` dentro do limite esperado, `missing_columns` só onde a era realmente não publica a coluna.
4. Comite junto a adaptação dos consumidores (publicações, marts, documentação com os nomes antigos/novos e a data) — não existem dois layouts em paralelo no mesmo lake. Ver a regra de migração na [norma do lake](../normas/lake.md#regra-de-migração-das-colunas) e a [§10](../normas/lake.md#10-trocar-o-layout-do-conversor-ou-renomear-datasets).

## 5. Auditar

```bash
quantilica lake audit --lake /dados/lake --colunas
quantilica lake audit --lake /dados/lake --dominios   # se o contrato declarar domínios
```

`--colunas` confere nomes/tipos contra a norma, divergência contrato×rodapé e `cast_nulls` acima do limite; `--dominios` confere se cada domínio declarado existe no lake. As categorias de achado e o que fazer estão em [Montar o lake numa máquina nova](lake-maquina-nova.md#como-ler-o-relatório).

## Veja também

- [Contratos de dados](../conceitos/contratos-de-dados.md) — como o contrato funciona depois de adotado.
- [Evolução de layout (schema drift)](../conceitos/schema-drift.md) — eras históricas e o que muda quando a fonte muda.
- [Referência da CLI](../referencia/cli.md#lake-propor-contrato) — opções do comando.
