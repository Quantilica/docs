---
title: Cientista de dados de saúde pública — caminho rápido na Quantilica
description: Microdados do DATASUS, denominadores populacionais e estudos epidemiológicos. As ferramentas para quem trabalha SUS, SIM, SINASC, SIH.
---

# Cientista de dados de saúde pública

Você trabalha com microdados do SUS — mortalidade (SIM), nascimentos (SINASC), internações (SIH), atenção ambulatorial (SIA), cadastro de estabelecimentos (CNES). Sua rotina envolve baixar GBs de `.dbc`, juntar com denominadores populacionais, e produzir indicadores reproduzíveis.

## Suas três dores

| Dor | A ferramenta |
|---|---|
| Centenas de GB de microdados num FTP legado, sujeito a quedas | **[`datasus-fetcher`](../../fontes/saude/datasus-fetcher.md)** |
| Denominadores populacionais por município, ano, faixa etária | **[`ibge-sidra-fetcher`](../../fontes/ibge/ibge-sidra-fetcher.md)** (Censo, Estimativas) |
| Auditar exatamente qual versão do dado alimentou seu paper | **[Proveniência & Manifestos](../../conceitos/proveniencia.md)** |

## Por onde começar

1. **5 minutos:** baixe o SIH-RD de SP para o primeiro trimestre de 2024 via [Quickstart aba Saúde](../../quickstart.md).
2. **15 minutos:** inspecione os datasets do catálogo (são 113) com `quantilica datasus list`. Veja a estrutura e o tamanho antes de comprometer disco.
3. **30 minutos:** combine mortalidade do SIM com população do SIDRA para a taxa por 1.000 nascidos vivos — receita em [Mortalidade infantil × SUS](../receitas/mortalidade-sus.md).

### SIH-RD para SP em 3 linhas de CLI

```bash
# Listar o tamanho de um dataset antes de baixar (sem argumento, lista todos)
quantilica datasus list sih-rd

# Baixar internações hospitalares para SP, 2022–2023
quantilica datasus sync sih-rd --regions sp --start 2022-01 --end 2023-12 -o ./dados

# Converter .dbc para Parquet (formato colunar e tipado, lido com Polars)
quantilica datasus convert -i ./dados --lake ./lake
```

O `convert` exige o extra `analysis` (`quantilica install datasus --extra analysis`) e grava o Parquet em `lake/datasus/sih-rd/ano=<ano>/mes=<mês>/sih-rd_<AAAAMM>.parquet`.

```python
# Leitura após a conversão: o dataset inteiro, de forma preguiçosa
from pathlib import Path

import polars as pl
from quantilica.analytics.lake import scan_dataset

sih = scan_dataset(Path("lake/datasus/sih-rd"))
print(sih.select(pl.len()).collect().item(), "internações")
print(sih.select("ano", "mes", "diag_princ").head().collect())
```

## O conceito que importa para você

> **[Reprodutibilidade](../../conceitos/principios.md#reprodutibilidade)** — o DATASUS republica arquivos antigos quando há correção, frequentemente sem mudar o nome. O `datasus-fetcher` guarda cada versão com a data da fonte no nome (`@AAAAMMDD`), ao lado do manifesto SHA-256, e o comando `archive` move as versões superadas para outro diretório: dá para provar com qual versão exata você trabalhou.

## Padrões que economizam tempo

- **Filtre cedo.** Use `--regions sp --regions rj --regions mg` (a opção é repetível) e `--start 2020-01 --end 2023-12` antes de qualquer download massivo. Centenas de GB começam pequenos quando você sabe o recorte.
- **`.dbc` precisa de leitor próprio.** Use `datasus_fetcher.read_dbc` para um arquivo ou converta o diretório para Parquet com `quantilica datasus convert` (que grava com o [`quantilica-analytics`](../../fundacoes/quantilica-analytics.md)). `pd.read_csv` não abre.
- **Baixe dicionários junto.** `quantilica datasus sync --docs` traz os PDFs de descrição dos campos — sem eles, códigos como `RACACOR=4` ou `CAUSABAS=I64` são opacos.
- **Use `--dry-run` antes do download real.** Mostra tamanho total e número de arquivos. Evita surpresa de 50 GB.

## Caminho de aprofundamento

- [`datasus-fetcher` — referência completa de CLI](../../fontes/saude/datasus-fetcher.md)
- [Princípios — Resiliência](../../conceitos/principios.md#resiliência) — entenda como retry e versionamento funcionam.
- [Receitas](../receitas/index.md) — receitas que cruzam saúde com outras fontes.
