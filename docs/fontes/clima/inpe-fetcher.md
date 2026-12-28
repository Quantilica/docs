---
title: inpe-fetcher — Focos de queimadas do INPE
description: Coleta os focos de calor do Programa Queimadas do INPE desde 1998, descarta regravações sem mudança de dado e converte para o lake Hive em Parquet.
---

# `inpe-fetcher`

O `inpe-fetcher` coleta os focos de queimadas e incêndios que o Programa Queimadas do Instituto Nacional de Pesquisas Espaciais (INPE) publica em CSV, num servidor com listagem de diretório, e converte os arquivos para o lake Hive em Parquet. Um foco é a detecção de calor por satélite num ponto do território, com data e hora, município, bioma e, nos arquivos mais novos, a potência radiativa.

| | |
|---|---|
| **Fonte** | INPE, Programa Queimadas, servidor de dados `dataserver-coids.inpe.br` (listagem de diretório) |
| **Formato** | CSV (UTF-8, separador vírgula); o mensal de 2023 e os anuais vêm em ZIP |
| **Organização** | 2 datasets no lake (`focos` e `focos-historico`), alimentados por 3 pastas de arquivos brutos (mensal, diário e anual) |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

O servidor publica arquivos de até 389 MB (um por mês), um por dia e um por ano (de 2 a 112 MB), desde 1998. O pacote cobre o Brasil.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install inpe --extra analysis

# Ou como biblioteca no seu projeto
uv add 'inpe-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica inpe list
quantilica inpe sync diario -o ./data/inpe
```

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica inpe list` | Mostra o catálogo lido da listagem da fonte, com o que o pacote baixa e o que não baixa |
| `quantilica inpe check` | Verifica o que mudou na fonte, sem baixar |
| `quantilica inpe sync` | Baixa o mensal e o diário do Brasil e o anual de todos os satélites. Aceita uma família só (`mensal`, `diario` ou `anual`). Padrão de saída: `/data/inpe` |
| `quantilica inpe convert -i <entrada> --lake <lake>` | Converte o acervo bruto para o lake Hive |

## Conjuntos

O catálogo é lido da listagem de diretório do servidor a cada execução, então mostra o que a fonte publica no dia. O pacote baixa:

| Pasta no bruto | Arquivo na fonte | Desde | Dataset no lake |
|---|---|---|---|
| `focos-mensal` | `mensal/Brasil/focos_mensal_br_<AAAAMM>` (ZIP em 2023, CSV de 2024 em diante) | 2023-01 | `focos` |
| `focos-diario` | `diario/Brasil/focos_diario_br_<AAAAMMDD>.csv`, numa janela de cerca de 30 dias | | `focos` |
| `focos-historico` | `anual/Brasil_todos_sats/focos_br_todos-sats_<AAAA>.zip` | 1998 | `focos-historico` |

- `focos`: focos de 2023 em diante, com identificador único (`id`), município e potência radiativa.
- `focos-historico`: focos de 1998 a 2022 de todos os satélites, sem `id`.

O `list` mostra também o que a fonte publica e o pacote ainda não coleta: o anual do satélite de referência do Brasil e as pastas da América do Sul. Ficam fora do catálogo os focos por estado e a janela de dez minutos. O mesmo servidor publica outros produtos do Programa Queimadas (área queimada, eventos, risco de fogo e variáveis meteorológicas), que este pacote não cobre.

## Particionamento no lake

- `focos` é particionado por `ano` e `mes`, com um Parquet por mês. Ele reúne o arquivo mensal e, no mês aberto, os diários dos dias que o mensal ainda não traz; um foco que está nos dois entra uma vez só, pelo `id`.
- `focos-historico` é particionado por `ano`, a partir do anual de todos os satélites de 1998 a 2022. Em 2023 os dois datasets se sobrepõem e o mensal vence, porque tem `id`; o anual de 2023 em diante fica só no bruto.
- O conversor não descarta colunas: cada campo sai com o nome e o tipo do contrato de colunas (coordenadas e medidas em número decimal, instantes em UTC, códigos e nomes em texto), o campo vazio vira nulo e os espaços em volta do valor saem. Um cabeçalho novo na fonte (coluna a mais ou a menos) é erro explícito da conversão, e não coluna perdida.

## Regravação e frescor

A fonte regrava arquivos já publicados: o mensal do mês em curso todo dia, de madrugada; o diário do dia várias vezes; e anos fechados de tempos em tempos.

- Depois de cada download, o pacote compara o conteúdo normalizado do arquivo (sem BOM, sem diferença de quebra de linha, dentro do ZIP) com o da versão anterior. Se o dado é o mesmo, descarta o arquivo novo e o lake não reconverte nada (`skipped`); se mudou, guarda as duas versões lado a lado.
- O mês em curso é conferido a cada 12 horas e o diário a cada hora. Mês, ano ou dia fechado com o mesmo tamanho na fonte só é conferido de novo depois de 30 dias.
- O ritmo é de uma requisição por segundo ao servidor, com duas transferências ao mesmo tempo e pausa do host inteiro depois de um 429.

## Limitações conhecidas

- O pacote cobre só o Brasil; as pastas da América do Sul aparecem no `list`, sem download.
- O mês aberto muda a cada dia: os números do mês em curso não são os finais.
- Cada linha é a detecção de um satélite, e o número de satélites ativos varia de um ano para outro. Para comparar anos, use um satélite só.
- `-999` em `numero_dias_sem_chuva` e `risco_fogo` quer dizer "sem valor"; troque por nulo antes de calcular.
- Latitude e longitude são números decimais, em graus; os espaços que a fonte publica em volta do valor saem na conversão.

## Dados pessoais

Os arquivos descrevem focos de calor em pontos do território e não identificam pessoas.

## Licença dos dados

A página de dados abertos do Programa Queimadas não declara licença nem termos de uso. Os dados são públicos pela Lei 12.527/2011 (Lei de Acesso à Informação) e pelo Decreto 8.777/2016 (conferido em 2026-12-09). O pacote é distribuído sob licença MIT.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/inpe-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/inpe-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
