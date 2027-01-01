---
title: Evolução de layout (schema drift)
description: Como o lake absorve anos de layout mudando na fonte, renameações, colunas que nascem ou morrem e séries históricas com um único contrato.
---

# Evolução de layout (schema drift)

Fontes públicas brasileiras mudam de layout sem avisar: coluna renomeada, campo novo em 2020, código que muda de tamanho, atributo descontinuado. O desenho do lake absorve isso com **um contrato por dataset** cobrindo a série histórica inteira — em vez de um schema por arquivo. A norma está em [§9.1 do lake](../normas/lake.md#91-tratamento-de-schema-drift-e-múltiplas-eras-históricas); esta página é o caminho prático.

## Contrato como superconjunto canônico

O contrato declara a **união** das colunas relevantes de todas as eras, já com os nomes canônicos modernos (`snake_case` ASCII):

```toml
[[coluna]]
nome = "remuneracao_media_nominal"
nome_na_fonte = ["VL_REMUN_MEDIA_NOM", "remuneracao_media"]
tipo = "decimal(18,2)"
separador_decimal = ","
```

- `nome_na_fonte` é a lista de **sinônimos por era**: o nome que a coluna teve em cada safra. O casamento ignora caixa, acentos, espaços e pontuação, e sinônimo declarado por outra coluna tem prioridade sobre o nome próprio (ver [Contratos de dados](contratos-de-dados.md#casamento-de-cabeçalho)).
- O nome original da fonte fica registrado no contrato, nunca no Parquet.

## Os três movimentos do drift

### 1. Coluna renomeada entre eras

Mesma coluna, nome novo na fonte. Trata-se com sinônimo novo em `nome_na_fonte` — a coluna do lake não muda, arquivos antigos e novos leem no mesmo schema.

```toml
nome_na_fonte = ["VL_REMUN_MEDIA_NOM", "remuneracao_media", "REMUN_MED_NOM"]
```

### 2. Coluna que nasce (ou morre) no meio da série

Com o contrato tipado, a coluna declarada ausente naquele arquivo é **omitida** do Parquet e registrada em `quantilica.missing_columns`. Quem lê com `union_by_name`/`scan_dataset` recebe a união das eras com a coluna presente como nulos do tipo do contrato — sem arquivo inchado de colunas nulas e sem apagar a distinção entre “a era não publicava” e “publicava tudo nulo”.

O que o leitor vê: a coluna existe na união das eras, nula (com o tipo do contrato) exatamente nos arquivos das eras que não a publicavam — `scan_dataset`/`union_by_name` fazem a recomposição.

> O padrão antigo — injetar a coluna ausente como `NULL` tipado no frame antes de validar (ver o exemplo histórico em [Cenários](../normas/cli-fetchers/cenarios-e-casos.md#173-evolução-de-layout-schema-drift-e-múltiplas-eras-históricas)) continua válido para conversores **fora** do `LakeWriter` tipado. No caminho do lake, quem cuida da união é o leitor; o arquivo grava só o que a era tinha.

### 3. Coluna por ano (série anual)

Quando a fonte publica uma coluna por ano (`ANO 2025`, `ANO 2026`…), declara-se um template `anos = [primeiro, teto]` com `{ano}` nos nomes. Cada ano presente vira coluna na posição da entrada, em ordem crescente; ano novo na fonte **não** muda o hash do contrato nem reconverte os antigos. Detalhes em [Contratos de dados](contratos-de-dados.md#série-anual).

## Quando a fonte muda de verdade

Nem toda mudança é absorvível por sinônimo. Sinais de que é hora de tratar como mudança de contrato (e, se renomear/retipar, de **reconstruir a fonte**):

| Sintoma | Significado provável | Ação |
|---|---|---|
| `cast_nulls` dispara numa coluna | Formato mudou (data virou texto, separador trocou) | Meça a distribuição no bruto novo; ajuste `formato`/`separador_decimal` e suba `contract_version` |
| Coluna extra recusada (`colunas_extras = "erro"`) | Campo novo na fonte **ou** coluna renomeada sem sinônimo | Se for a mesma coluna: sinônimo. Se for campo novo: declare a coluna no contrato |
| `obrigatoria` ausente | Coluna essencial removida/renomeada | Investigue antes de “corrigir” o contrato — pode ser quebra real da fonte |
| Arquivo inteiro recusado por `max_invalid_frac` | Layout migrou de formato | Não suba a tolerância para passar: corrija o formato por era (lista de formatos) ou tolere **naquela coluna**, medido |

O procedimento de adoção/migração completo está em [Migrar para contrato tipado](../guias/migrar-para-contrato-tipado.md); a regra de ouro é: **nunca `max_invalid_frac = 1.0` para fazer o erro sumir** sem medir — ele troca recusa por nulos contínuos.

## Eras no código do conversor

Para conversores manuais (fora do `LakeWriter` tipado), o padrão consolidado é:

1. Renomear aliases históricos da safra aos nomes canônicos (mapa por era derivado do arquivo/ano).
2. Projetar o frame/scan na ordem e nos tipos do contrato, preenchendo ausentes com `NULL` tipado quando o destino exige schema físico único.
3. Travar tipos com o contrato (`cast`/`validate` no caminho Python) e nunca deixar o motor inferir tipo por arquivo.

Esse padrão histórico está detalhado — com código — em [Cenários e casos especiais §17.3](../normas/cli-fetchers/cenarios-e-casos.md#173-evolução-de-layout-schema-drift-e-múltiplas-eras-históricas). No caminho tipado atual, os passos 1–2 são absorvidos pelo casamento de cabeçalho e pelo `missing_columns`.

## Veja também

- [Contratos de dados](contratos-de-dados.md) — o motor que aplica o contrato.
- [Migrar para contrato tipado](../guias/migrar-para-contrato-tipado.md) — reconstruir a fonte ao mudar nome/tipo.
- [Identificadores de dataset](../normas/identificadores.md) — quando a mudança é de nome de dataset, não de coluna.
