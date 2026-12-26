---
title: ans-fetcher — Saúde suplementar (ANS)
description: Coleta os dados abertos da ANS (operadoras, beneficiários, contabilidade, ressarcimento ao SUS e NIP) e converte sete datasets para o lake Hive em Parquet.
---

# `ans-fetcher`

O `ans-fetcher` coleta os dados abertos da Agência Nacional de Saúde Suplementar (ANS), o órgão que regula os planos privados de saúde, e os converte para o lake Hive em Parquet. A fonte é um índice de pastas (Apache), sem API: cada conjunto é uma pasta, e a listagem da pasta é o catálogo.

| | |
|---|---|
| **Fonte** | `dadosabertos.ans.gov.br/FTP/PDA/`, índice de pastas dos dados abertos da ANS |
| **Formato** | CSV (UTF-8 e Latin-1, separador `;`, decimal com vírgula) e ZIPs de CSV |
| **Organização** | 7 datasets, um grupo de download e uma pasta no lake para cada um |
| **Escopo do pacote** | download e conversão para Parquet. A carga em banco não faz parte dele |

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install ans --extra analysis

# Ou como biblioteca no seu projeto
uv add 'ans-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

O extra `analysis` é necessário para a conversão ao lake.

**Requisitos:** Python 3.12+

## Primeiro dado

```bash
quantilica ans sync hc-ressarcimento -o ./data/ans
```

O `hc-ressarcimento` é um CSV por ano, de poucos kilobytes, e serve para conferir a instalação. O ICB (beneficiários) tem cerca de 25 GB de ZIPs: peça-o pelo nome só quando for usá-lo.

## Comandos

| Comando | O que faz |
|---|---|
| `quantilica ans list` | Lista o catálogo, lido da listagem do servidor |
| `quantilica ans check` | Verifica, só com `HEAD`, o que mudou na fonte (`ETag` e `Last-Modified`); nada é baixado |
| `quantilica ans sync` | Baixa tudo, ou só um grupo ou dataset. Apelidos: `icb`, `cadop`, `operadoras`, `contabeis`, `ressarcimento`, `beneficiarios` e `regiao` |
| `quantilica ans discover` | Alarme de mudança na fonte: pasta nova, nome de arquivo fora do padrão, mês do ICB incompleto, período que a ANS já devia ter publicado. Com `--json` e `--fail-on-change` serve a automação |
| `quantilica ans convert -i <entrada> -o <lake>` | Converte o acervo bruto para o lake Hive; `--dataset` filtra um dataset |
| `quantilica ans pipeline` | Encadeia o download e a conversão |

## Conjuntos

| Dataset | O que é | Partição no lake |
|---|---|---|
| `icb-beneficiarios` | Beneficiários por operadora, município, sexo, faixa etária e plano; um ZIP por competência e UF, de 2021-05 em diante | `ano=`/`mes=` (um Parquet por mês, com as 28 UFs) |
| `operadoras-ativas` | Cadastro (Cadop) das operadoras com registro ativo | nenhuma (retrato) |
| `operadoras-canceladas` | Cadastro (Cadop) das operadoras com registro cancelado | nenhuma (retrato) |
| `demonstracoes-contabeis` | Saldo de cada conta do Plano de Contas por operadora e trimestre, de 2001 em diante | `ano=`/`trimestre=` |
| `hc-ressarcimento` | Percentual histórico de cobrança do ressarcimento ao SUS, um CSV por ano | `ano=` |
| `nip` | Demandas dos consumidores (Notificação de Intermediação Preliminar), um CSV por ano desde 2011 | `ano=` |
| `benef-regiao` | Beneficiários por região geográfica, um trimestre por arquivo dentro de um ZIP | `ano=`/`mes=` |

Os arquivos baixados ficam em `<saida>/<dataset>/<dataset>_<período>[_<uf>]@<AAAAMMDD>.<ext>`. Todos os datasets se ligam pelo registro da operadora (6 dígitos, completado com zeros à esquerda), e o ICB e o NIP trazem o município pelo código do IBGE de 6 dígitos.

## Como a coleta funciona

- **O catálogo é a listagem.** O fetcher não fixa ano nem mês final: o período novo aparece no dia em que a ANS o publica. Um nome de arquivo que nenhum padrão reconhece nunca vira entrada com período chutado; vai para o log e para o `discover`.
- **Frescor por `HEAD`.** A fonte responde `HEAD` com `ETag`, `Last-Modified` e `Content-Length` e aceita `Range`. Arquivo que não mudou não é baixado de novo; `ETag` novo baixa o arquivo inteiro como versão nova, guardada ao lado da anterior. O download interrompido continua por `Range`.
- **Poucas conexões.** O `sync` mantém duas conexões e um intervalo entre as requisições, porque o ICB tem cerca de 1.850 ZIPs e o `HEAD` de frescor passa por todos.
- **Listagem que falha não derruba o resto.** Uma pasta que dá erro (404, manutenção, formato novo do índice) vira o item `descoberta:<grupo>`; os demais grupos seguem, o `sync` sai com 3 (1 se nada foi verificado) e o `check` mostra o item como `listing-error`.
- **Regravação em massa.** A ANS regrava arquivos antigos sem aviso: em dezembro de 2026, 60 competências do ICB (cerca de 24 GB) e os 16 CSV do NIP (cerca de 1,4 GB) ganharam a mesma data de modificação. Cada regravação é uma versão nova no bruto e nada se apaga; o lake lê só a versão vigente.
- **Cadência.** O ICB sai com defasagem de cerca de dois meses, as demonstrações contábeis de 70 a 80 dias depois do fim do trimestre, o NIP e o ressarcimento têm um arquivo por ano e a Cadop é regerada todo dia.

## Particionamento no lake

As partições vêm do nome do arquivo (ou do membro do ZIP), não das linhas. Pela regra de agrupamento de partições, o que não é tempo não vira partição: as 28 UFs de um mês do ICB vão num só Parquet, com a UF do ZIP na coluna `sigla_uf_arquivo`, o ZIP de origem de cada linha em `_origem` e a proveniência por ZIP no rodapé. Um mês do ICB incompleto não é gravado e vira erro; a UF que chega depois, ou o ZIP regravado, refaz o mês. Tudo é tipado por contrato de colunas.

## Política de frescor

**HEAD ou manifesto**: o `check` e o `sync` comparam `ETag` e `Last-Modified` com o manifesto da última versão baixada.

## Limitações conhecidas

- A Cadop é regerada todo dia, e cada regeração com `ETag` novo vira um arquivo bruto novo.
- O `sync` sem filtro lê cerca de 96 pastas e faz cerca de 1.980 `HEAD`; para uma coleta frequente, peça os grupos pelo nome e deixe o `icb` e as `demonstracoes-contabeis` para uma execução mensal.
- O `sync` não filtra por período dentro de um grupo. O ZIP regional traz só os trimestres recentes, e o lake mantém os já convertidos.
- Fora desta versão: o TISS (cerca de 200 GB), o SIB individual, a RPC/NTRP, os demais conjuntos do índice e os dicionários de dados da ANS.
- Só as demonstrações contábeis têm quebra de esquema (duas eras, duas codificações e três formatos de data); a página do dataset descreve cada uma.

## Dados pessoais

Os conjuntos são agregados e cadastros de pessoa jurídica, com duas exceções que o lake espelha como a fonte publica, com as colunas marcadas como `Dado pessoal` no contrato:

- **Cadop** (`operadoras-ativas` e `operadoras-canceladas`): nome do representante legal, telefone, fax e e-mail de contato da operadora; parte dos contatos é de pessoa física.
- **NIP**: idade, sexo, UF e município de domicílio do beneficiário (sem nome nem data de nascimento).

Quem exibir esses dados em uma página ou API decide à parte o que mostrar.

## Documentação dos dados

O que cada dataset contém, as variáveis, o esquema do lake e os cuidados de uso estão nas páginas de dados do coletor, importadas da última versão publicada.

## Saiba mais

- [Changelog do pacote](https://github.com/Quantilica/ans-fetcher/blob/main/CHANGELOG.md)
- [Repositório](https://github.com/Quantilica/ans-fetcher)
- [Proveniência e manifestos](../../conceitos/proveniencia.md) e [Parquet + Polars](../../conceitos/parquet-polars.md)
