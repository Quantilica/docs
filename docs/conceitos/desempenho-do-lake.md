---
title: Desempenho do lake
description: Opções canônicas de Parquet do lake, custo medido da conformação tipada e do desvio de CSV ultralargo, e como repetir as medições.
---

# Desempenho do lake

Esta página registra **o que está fixado** nas opções de escrita do lake e **quanto custa** a conformação tipada, com números medidos (não ilustrativos): tudo que afirma tamanho/tempo aqui veio de benchmark executado, e o caminho para repetir está no fim.

## Opções canônicas do Parquet

Uma única função de opções nos dois motores define todo Parquet do lake (norma §9.4, “Opções do Parquet”):

| Opção | Valor | Por quê |
|---|---|---|
| Compressão | `zstd`, nível **explícito** (fixado por benchmark na função de opções) | Nível padrão é implícito do motor e muda entre versões |
| Estatísticas de coluna | ligadas | Base do *predicate pushdown* por row group |
| Dicionário | ligado | Cobre baixa cardinalidade sem tipo `dictionary` no Arrow |
| Row group | **122.880 linhas** (salvo benchmark em contrário) | Granularidade do pushdown × overhead de rodapés |
| Texto | `string` (UTF-8), nunca `large_string` | Schemas idênticos entre arquivos |

Medição local de conferência (2027-01-01, máquina de 16 núcleos, Python 3.15.3, Polars 2.2.0, DuckDB 2.0.1; Parquet sintético de 1.000.000 linhas ordenadas por data, 13,6 MB): variando só row group e nível zstd com o script `benchmarks/parquet_options.py` do analytics, o tamanho variou de 12,9 a 13,7 MB (zstd 9 economiza ~5% e escreve mais devagar), o filtro por faixa clustered ficou em 1–2 ms em todas as combinações e o scan completo, em 2–4 ms. Ou seja: **neste perfil**, compressão manda no tamanho e row group manda no scan — o defaults canônico (122.880 + nível explícito) está na região plana das duas curvas. Para outro perfil (coluna de texto longa, filtro não-clusterizado), rode o script no seu arquivo antes de desafiar a norma.

## Quanto custa conformar (contrato tipado)

Benchmark `benchmarks/conform_polars.py` do analytics: frame **sintético de texto** de 200.000 linhas, uma coluna por parser, contrato com separador declarado; mesma máquina da medição acima, 2 repetições.

| Coluna (parser) | `conform_polars` | s/milhão de linhas |
|---|---|---|
| `decimal(18,2)`, separador `,` | 0,05 s | 0,25 |
| `decimal(18,2)`, automático | 0,05 s | 0,26 |
| `int32` | 0,01 s | 0,07 |
| `date` (`dmy`) | 0,05 s | 0,23 |
| `bool` (`S`/`N`) | 0,01 s | 0,06 |
| `float64`, separador `,` | 0,03 s | 0,17 |
| `string` com sentinela | ~0 s | 0,00 |
| **Contrato inteiro (7 colunas)** | **0,06 s** | **0,32** |

E o custo de escrita ponta a ponta, no mesmo corpus: `write_polars(contract=)` 0,17 s e `write_duckdb(contract=)` 0,99 s para as 200.000 linhas (inclui leitura do CSV e escrita do Parquet no caminho DuckDB). Leitura da tabela: em arquivo tipado, o parser de texto é barato o bastante para o contrato inteiro custar fração de segundo por milhão de linhas — o gargalo continua sendo I/O e compressão, não parsing. A notação científica e o separador automático são os casos caros documentados no código (`benchmarks/conform_polars.py`; ver também o docstring de `lake_tipos.conform_polars`).

## CSV ultralargo desvia do DuckDB

Acima de **1.000 colunas** (arquivo único, com cabeçalho), CSV sem contrato ou com contrato tipado não vai ao `COPY` do DuckDB: uma regressão medida do DuckDB 2.x em `read_csv → Parquet` com milhares de colunas tornava o caminho SQL inviável. O escritor desvia para leitura Polars/PyArrow em lotes de texto com a mesma conformação por lote (o limite de falhas é conferido antes de publicar qualquer parte). Contrato Python não desvia — ele não tem o caminho tipado por lote.

## Onde o tempo vai num build

Ordem de grandeza para o acervo completo (medida editorial do [guia de montar o lake](../guias/lake-maquina-nova.md#tempos-medidos)): `select` por hardlink em minutos, auditoria de rodapés em minutos, auditoria com os três leitores em dezenas de minutos. O disco é o gargalo dominante — SSD para o lake e para o `--scratch` vale mais que qualquer ajuste de row group.

## Repetir as medições

```bash
# Conformação tipada (frame sintético, sem rede)
cd quantilica-analytics
PYTHONPATH=src python benchmarks/conform_polars.py --rows 1000000 \
    --workdir /tmp/opencode/bench --repeat 2
python benchmarks/conform_polars.py --check        # Polars ≡ DuckDB linha a linha (pequeno)

# Opções de Parquet sobre um Parquet seu
python benchmarks/parquet_options.py SEU.parquet --filter-col data_pas --repeat 5
```

Os números de CSV×Parquet com arquivos oficiais (RAIS, CAGED, Tesouro) moram em [Parquet + Polars](parquet-polars.md#performance) e são gerados pelos scripts versionados em `docs/benchmarks/` (`measure_formats.py` → `data/results.json`) — toda afirmação com número neste site tem script e JSON correspondentes.

## Veja também

- [Parquet + Polars](parquet-polars.md) — CSV×Parquet com arquivos oficiais e workflows eficientes.
- [Montar o lake numa máquina nova](../guias/lake-maquina-nova.md#tempos-medidos) — tempos de build/audit do acervo.
- [Referência da CLI](../referencia/cli.md#lake-build) — `--workers`, `--memory`, `--threads`, `--scratch`.
- [Variáveis de ambiente](../referencia/variaveis-de-ambiente.md) — `QUANTILICA_DUCKDB_MEMORY`/`_THREADS` e congêneres.
