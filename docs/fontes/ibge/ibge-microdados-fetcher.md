---
title: ibge-microdados-fetcher — Microdados do IBGE (PNAD Contínua trimestral)
description: Coleta os microdados da PNAD Contínua trimestral do FTP do IBGE, com o leiaute e os deflatores, e converte para o lake Hive em Parquet.
---

# `ibge-microdados-fetcher`

O `ibge-microdados-fetcher` coleta os microdados do Instituto Brasileiro de Geografia e Estatística (IBGE) e os converte para o lake Hive em Parquet. A versão atual traz a **PNAD Contínua trimestral**: uma linha por pessoa moradora de domicílio da amostra, de 2012-T1 em diante, com os pesos amostrais e os 200 pesos replicados, mais os deflatores do rendimento. O Censo 2022 (amostra), a PNAD anual, a POF, a PNS e a PeNSE entram depois como outros grupos do mesmo catálogo.

| | |
|---|---|
| **Fonte** | FTP do IBGE (`ftp.ibge.gov.br`, índice Apache servido por HTTPS), pasta de microdados da PNAD Contínua trimestral |
| **Formato** | ZIP com um `.txt` de largura fixa (3.478 caracteres por registro, 420 variáveis); o leiaute é o `input` oficial em SAS |
| **Organização** | 2 grupos coletados (`pnadc-trimestral` e `pnadc-deflatores`) e 5 datasets no lake; um ZIP por trimestre |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install ibge-microdados --extra analysis

# Ou como biblioteca no seu projeto
uv add 'ibge-microdados-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica ibge-microdados sync pnadc-deflatores -o ./data/ibge-microdados
```

O grupo `pnadc-deflatores` é um único arquivo pequeno e serve para conferir a instalação. O grupo `pnadc-trimestral` baixa um ZIP de 130 a 229 MB por trimestre (cerca de 12 GB para a série inteira, 59 trimestres em 25/12/2026), então rode-o com espaço em disco e tempo de sobra.

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica ibge-microdados list` | Lista o catálogo, lido da listagem do servidor: um ZIP por trimestre, mais o dicionário e o `input` e os deflatores |
| `quantilica ibge-microdados check` | Verifica, só com `HEAD`, os trimestres novos e as republicações (`Last-Modified` e `ETag`) |
| `quantilica ibge-microdados sync` | Baixa um grupo ou todos (`pnadc-trimestral`, `pnadc-deflatores`). Padrão de saída: `/data/ibge-microdados` |
| `quantilica ibge-microdados convert -i <entrada> -o <lake>` | Converte o acervo bruto para o lake Hive; `--dataset` filtra um dataset |
| `quantilica ibge-microdados pipeline` | Encadeia o download e a conversão |

## Conjuntos

| Dataset | O que é | Origem | Período |
|---|---|---|---|
| `pnadc-trimestral` | Uma linha por pessoa e trimestre, com 220 variáveis (identificação, demografia, educação, trabalho, rendimento e as variáveis derivadas) | `PNADC_<TT><AAAA>[_<AAAAMMDD>].zip` | 2012-T1 em diante |
| `pnadc-trimestral-pesos` | A chave da pessoa e os 200 pesos replicados, na mesma ordem | o mesmo ZIP | 2012-T1 em diante |
| `pnadc-deflatores` | Deflatores do rendimento habitual e efetivo por trimestre móvel e UF | `Deflatores.zip` (planilha `.xls`) | 2012 em diante |
| `pnadc-trimestral-v1-ponderacao` | A chave da pessoa, o desenho da amostra e os pesos amostrais **antes da reponderação de 15/08/2025** | acervo fechado, sem origem remota | 2012-T1 a 2023-T3 |
| `pnadc-trimestral-v1-pesos` | Os 200 pesos replicados da ponderação anterior | o mesmo acervo | 2012-T1 a 2023-T3 |

Os arquivos baixados ficam em `<saida>/<dataset_id>/<dataset_id>_<AAAA>-T<n>@<AAAAMMDD>.zip` (por exemplo, `pnadc-trimestral/pnadc-trimestral_2026-T3@20261118.zip`). O dicionário e o `input` vão para `_documentacao/pnadc-trimestral/` e são lidos na conversão.

## Como a coleta funciona

- **Catálogo vindo do servidor.** Os trimestres são descobertos na listagem do FTP, sem ano final no código: o primeiro ZIP de 2027 aparece sozinho.
- **Republicação vira versão nova.** O IBGE reponderou quase toda a série em 15/08/2025 (projeção do Censo 2022) e corrigiu alguns trimestres depois. O trimestre republicado muda de `Last-Modified` e, até 2024, de nome; o fetcher guarda cada versão com o carimbo do `Last-Modified`, ao lado da anterior, e o lake lê a mais nova.
- **Ponderação anterior em pasta própria.** O acervo anterior à reponderação (2012-T1 a 2023-T3) fica em `pnadc-trimestral-v1/`, que o `sync` não toca, e alimenta os dois datasets `pnadc-trimestral-v1-*`. A chave `(codigo_upa, numero_selecao_domicilio, painel, numero_ordem_pessoa)` mais `ano` e `trimestre` junta cada pessoa da ponderação anterior à da atual.
- **Leiaute pela largura do registro.** O `input` tem uma versão por ZIP de documentação; a conversão escolhe a mais recente cuja largura (3.478) bate com a do arquivo de dados e para se nenhuma bater.

## Particionamento no lake

`pnadc-trimestral`, `pnadc-trimestral-pesos` e os dois datasets da ponderação anterior são particionados por `ano` e `trimestre` (`ano=AAAA/trimestre=T1..T4`, vindos do nome do ZIP); `pnadc-deflatores` não tem partição. Tudo é tipado por contrato de colunas: códigos e identificadores como texto, pesos como `float64`, rendimentos como `decimal(12,2)` e contagens como `int32`.

## Política de frescor

**HEAD ou manifesto**: o servidor responde `HEAD` com `Last-Modified`, `ETag` e `Content-Length` e aceita `Range`. O `check` e o `sync` comparam esses campos com o manifesto da última versão: o que não mudou não é baixado de novo.

## Limitações conhecidas

- Os nomes descritivos cobrem identificação, demografia e as variáveis derivadas (`VD*`); as demais perguntas do questionário levam o código da fonte e uma sigla da pergunta.
- Os rótulos das categorias só existem na planilha do dicionário oficial; a descrição de cada coluna os resume.
- Os rendimentos deflacionados com versões antigas dos deflatores não batem com os da série reponderada.
- Fora desta versão: a PNAD Contínua anual por visita, a POF, a PNS, a PeNSE e o Censo 2022. O Censo Agropecuário não tem microdados públicos.

## Dados pessoais

Não há nome nem documento. Há quase-identificadores (unidade primária de amostragem, estrato, domicílio) e a data de nascimento completa. O fetcher espelha o que a fonte publica, e o cuidado no uso é de quem consome o dado.

## Documentação dos dados

O que cada dataset contém, as variáveis, o esquema do lake e os cuidados de uso estão nas páginas de dados do coletor, importadas da última versão publicada.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/ibge-microdados-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/ibge-microdados-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
