---
title: Rotular com domínios
description: Como juntar rótulos aos códigos de um dataset do lake com quantilica lake rotular, usando os domínios declarados no contrato de colunas.
---

# Rotular com domínios

Códigos ficam **brutos** no lake de propósito: são `string`, preservam zeros à esquerda e o código de “ignorado” (`9`, `99`) é valor, não ausência. O significado deles vive em **datasets de domínio** no próprio lake, declarados no [contrato de colunas](../conceitos/contratos-de-dados.md) por coluna (`dominio`, `dominios_agrupamento`, `dominios_por_epoca`).

O `quantilica lake rotular` junta esses rótulos ao lado do código, sem alterar o lake:

```bash
quantilica lake rotular datasus sim-do -p ano=2022 -c sexo -o sim-2022.csv
```

## O que sai

Para cada coluna ligada a um domínio, o dataset ganho uma coluna de rótulo ao lado do código, que permanece:

| Coluna de código | Coluna de rótulo | Origem |
|---|---|---|
| `sexo` | `sexo_rotulo` | domínio principal |
| `sexo` | `sexo_<tabela>` | domínio não principal, com `--agrupamentos` |
| `ocupacao` | `ocupacao_rotulo`, `ocupacao_rotulo_n0`…`_n<k>` | tabela hierárquica, com `--niveis` (`n0` = nível mais amplo) |

Regras que valem sempre:

- O comando lê o dataset `dominio-colunas` da fonte para saber qual tabela vale para cada coluna — não é preciso passar tabela na mão.
- **Tabela hierárquica** (uma linha por nível: capítulo → subcapítulo → item): o rótulo é o do nível mais específico e a saída **nunca tem mais linhas** que a entrada.
- **Código sem rótulo** fica com rótulo nulo, e o comando informa quantos por coluna — código fora da tabela é achado para investigar, não erro silencioso.
- `dominio_posicao`/`dominio_tamanho` do contrato valem quando só uma fatia do valor é o código; sem `tamanho`, vale o comprimento máximo do código da tabela.
- Código cujo sentido **muda com o tempo** (`dominios_por_epoca`, dataset `dominio-epocas`): usa a tabela do ano/competência da linha; período sem tabela fica sem rótulo.

## Escolher linhas e saída

Sem `--saida`, o comando mostra as linhas na tela (padrão: 20). Com `--saida` (`.parquet` ou `.csv`, pela extensão), materializa **um recorte** — nunca dentro do lake:

| Opção | Efeito |
|---|---|
| `-c`, `--coluna` | Só esta coluna codificada; repetível ou por vírgula. Sem a opção: todas as ligadas a um domínio |
| `-p`, `--particao ANO=2024` | Só esta partição/valor; repetível; `ano=2023,2024` vale “um destes” |
| `-n`, `--limite N` | No máximo N linhas |
| `--tudo` | Com `--saida`, aceita materializar o dataset inteiro (sem `--particao` nem `--limite`) |
| `--agrupamentos` | Junta também os agrupamentos (faixa, capítulo, região) |
| `--niveis` | Uma coluna de rótulo por nível hierárquico |
| `--data-da-linha COLUNA` | Vigência do domínio pela data de cada linha; data nula vale o vigente |
| `--data-referencia AAAA-MM-DD` | Vigência nesta data (início ≤ data ≤ fim; ponta aberta não encerra) |

O guarda de materialização é proposital: escrever o dataset inteiro por acidente é caro e irreversível no destino; recorte por partição ou `--tudo` explícito evita isso.

## Vigência: qual tabela vale quando o código muda de sentido

Um mesmo código pode significar coisas diferentes em épocas diferentes (procedimentos redefinidos, novas versões de classificação). O contrato declara a tabela por período:

```toml
dominios_por_epoca = [
  { dominio = "dominio-sia/procedimentos-a", ate = "2007" },
  { dominio = "dominio-sia/procedimentos-b", desde = "2008" },
]
```

Na rotulagem, a época vem da linha (`--data-da-linha`) ou de uma data única (`--data-referencia`); sem nenhuma das duas, vale a tabela **vigente**. Períodos são inclusivos nas pontas e podem ser abertos (sem `desde` = vale desde sempre; sem `ate` = vale até o fim).

## Conferir se os domínios existem

Antes de rotular em produção, o auditoria confere a declaração contra o lake:

```bash
quantilica lake audit --lake /dados/lake --dominios
```

Cada `dominio`/`dominios_agrupamento` declarado cujo dataset ou tabela não existe no lake vira o achado `dominio_inexistente` (reprova). Os contratos vêm dos pacotes dos conversores; `--contratos` aponta contratos/pastas extras quando a fonte não é conversor da CLI. Detalhes das opções na [referência da CLI](../referencia/cli.md#lake-audit).

## Quando NÃO usar o `rotular`

- Para rotular **dentro do lake** de forma permanente: o comando é leitura — ele devolve um recorte rotulado, não reescreve o dataset. Rótulo persistido é decisão de modelagem (marts/publicações), não do conversor do bruto.
- Quando a tabela de domínio ainda não foi publicada como dataset no lake: primeiro grave os domínios como dado (conversor dos arquivos `.cnv`/`.dbf`/tabelas de códigos), depois rotule.
- Para validar código contra o domínio na escrita: o motor do lake **não** confere valores contra a tabela — favorito é papel da auditoria (`--dominios` confere a existência da tabela, não cada código).

## Veja também

- [Contratos de dados](../conceitos/contratos-de-dados.md) — as chaves `dominio*` e a fronteira semântico × documental.
- [Padronização de Lake Hive](../normas/lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet) — seção “Domínios como dado” (norma).
- [Referência da CLI](../referencia/cli.md#lake-rotular) — todas as opções do comando.
