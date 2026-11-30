---
title: rtn-fetcher — Resultado do Tesouro Nacional (RTN)
description: Baixa, lê e normaliza a gigantesca planilha Excel do RTN em tabelas de formato longo com hierarquia de contas pronta para engenharia de dados.
---

# Resultado do Tesouro Nacional (RTN)

**rtn-fetcher** domina a extração dos relatórios fiscais do Governo Federal Brasileiro.

O Tesouro Nacional publica os resultados primários (receitas e despesas) em uma pasta de trabalho Excel incrivelmente complexa. Este agente automatiza o `fetch-and-normalize`: baixa a planilha oficial e a lê em tabelas em formato longo (`Tbl`), preservando a hierarquia contábil; a API Python exporta para CSV (`write_table_to_csv`) e, com o extra `analysis`, converte para Polars/Parquet via CLI (`quantilica rtn convert`) ou `rtn_fetcher.lake`.

!!! warning "Pegadinhas da fonte oficial"

    - **Tabela Viva.** Os headers não estão em uma linha fixa. Cada uma das 24 abas tem cabeçalhos em linhas diferentes e células mescladas caóticas. O `rtn-fetcher` varre a planilha descobrindo o escopo dos dados dinamicamente; não tente carregar isso via `pd.read_excel(header=3)`.
    - **Hierarquia Implícita.** Um código contábil `1.2.3` na planilha não explica quem são seus pais. O fetcher reconstrói a árvore inteira gerando duas tabelas separadas: Tabela de Fatos e Tabela de Dimensão (Hierarquia de Contas).
    - **Mistura de Unidades Lógicas.** Abas `1.1` a `1.6` estão em milhões de Reais correntes; `1.1-A` a `1.5-A` e `1.2-B` trazem valores constantes deflacionados pelo IPCA (em milhões de R$); e `2.x-A` estão em % do PIB. Na leitura (`read_sheet`), `convert_value` multiplica por 1.000.000 quando o cabeçalho indica R$ milhões; na conversão para Parquet (extra `analysis`), `build_contract` tipa período e colunas.
    - **Períodos por Aba.** Cada aba tem uma única granularidade configurada em `SHEET_CONFIGS` (mensal nas `1.x`, anual nas `2.x` e trimestral nas `4.x`); o leitor interrompe a varredura ao encontrar colunas de outro tipo e gera colunas de período específicas: `year`/`month`, `year` ou `year`/`quarter`.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install rtn
quantilica install rtn --extra analysis

# Ou como biblioteca no seu projeto
uv add rtn-fetcher --index https://index.quantilica.com/simple/
uv add 'rtn-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

**Requisitos:** Python 3.12+

## CLI Oficial (Ambiente Unificado)

O comando `quantilica rtn sync` consulta a página de publicações do Tesouro na API APEX e baixa todas as planilhas da série histórica (grupo padrão `rtn`, em `.xlsx`/`.csv`) para `<output>/serie-historica/`. A conversão para Parquet no Hive Lake também está disponível na CLI via `quantilica rtn convert` (com `--extra analysis`); para leitura e exportação em CSV por aba, use a API Python (veja abaixo):

```bash
# Baixar todas as planilhas da série histórica do RTN (grupo padrão 'rtn')
quantilica rtn sync -o ./data

# Converter a série histórica mais recente para Parquet no Hive Lake (requer extra 'analysis')
quantilica rtn convert -i ./data --lake ./lake
```

---

## Estrutura de Extração (Abas e Dimensões)

O pacote domina as 24 abas mais cruciais de contas públicas do Excel do Tesouro Nacional:

| Aba | Descrição | Granularidade | Unidade |
|--------|-------------|--------|------|
| **1.1 a 1.6** | Séries correntes (Receitas, Despesas, Previdência) | Mensal | Milhões de R$ |
| **1.1-A a 1.5-A** | Séries a valores constantes (Deflacionadas) | Mensal | Milhões de R$ |
| **1.2-B** | Acumulado de 12-meses pelo IPCA | Mensal | Milhões de R$ |
| **2.1 a 2.5** | Resultados agregados correntes | Anual | Milhões de R$ |
| **2.1-A a 2.5-A** | Resultados versus o tamanho do país | Anual | % Fração do PIB |
| **4.1 a 4.2** | Orçamento Trimestral do Governo Central | Trimestral | Milhões de R$ |

---

## Uso via Python Puro (Engine Tbl Interna)

Para cenários sem a CLI, o fetcher tem uma classe própria e leve, a `Tbl`, para leitura em memória:

```python
from pathlib import Path
from rtn_fetcher import read_sheet, write_table_to_csv

filepath = Path("data/serie-historica/rtn_2024-12@20241230.xlsx")  # ou arquivo baixado via download_latest_file(Path("data"))

# Extrai os Fatos e as Dimensões Contábeis de uma vez
fato, contas = read_sheet(filepath, "1.2")

print(f"Fatos: {fato.nrows} linhas x {fato.ncols} colunas")
print(f"Dimensão Contábil: {contas.nrows} linhas x {contas.ncols} colunas")

write_table_to_csv(fato, Path("output/rtn_1_2_data.csv"))
```

## Saiba Mais

- **[Visão Geral do Tesouro](index.md)** — Todas as ferramentas do Tesouro (Finanças)
- **[tesouro-direto-fetcher](tesouro-direto-fetcher.md)** — Microdados do Tesouro Direto e análise de portfólio
