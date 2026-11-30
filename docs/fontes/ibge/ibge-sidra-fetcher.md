---
title: ibge-sidra-fetcher — Cliente Python para a API SIDRA do IBGE
description: SDK Python para extrair dados e metadados da API IBGE/SIDRA. Cliente sync e async, parsing de períodos, construtor de URL tipado, retry resiliente.
---

# Instituto Brasileiro de Geografia e Estatística (SIDRA)

Cliente Python para a API SIDRA do IBGE — com suporte para requisições assíncronas de metadados, construtores declarativos de URLs e sistema anti-falha de conexão.

!!! warning "Pegadinhas da fonte oficial"

    - **URLs indecifráveis.** O SIDRA usa pares de identificador/valor (`/t/1620/n1/all/v/116/p/all/d/m`). Isso é confuso e quebra scripts com facilidade. Use nossa abstração `Parametro` ao invés de concatenar *strings* manualmente.
    - **O produto cartesiano fatal.** Uma tabela com 3 classificações cruzadas vira milhares de linhas. Se você não especificar o filtro na URL, a API retornará cruzamentos absurdos e estourará a RAM.
    - **Limitação invisível por volume.** O IBGE trunca silenciosamente respostas de tabelas muito grandes (como o PIB Municipal ou o Censo) resultando em um erro genérico `503`. O fetcher fragmenta a requisição automaticamente: primeiro por período e, se ainda passar do limite da API, por lote de localidades, variável e classificações.
    - **Rate Limit Oculto.** Evite horários comerciais. Em scripts massivos, utilize o cliente `AsyncSidraClient` travado com um `asyncio.Semaphore` para não ser banido temporariamente pelo governo.

!!! info "Renomeado em 13/11/2026"

    O pacote antes se chamava `sidra-fetcher`. O nome novo é `ibge-sidra-fetcher` e o módulo é `ibge_sidra_fetcher`, sem módulo de compatibilidade: quem importava `sidra_fetcher` precisa trocar o import. As wheels antigas ficam congeladas como `sidra-fetcher`: o índice da Quantilica guarda da 0.10.5 à 0.11.0, e a 0.10.4 e as anteriores estão só no PyPI. No registro de fetchers o id é `ibge-sidra`; os apelidos `sidra` e `ibge` continuam funcionando na CLI.

    Quem tem o `sidra-fetcher` antigo instalado migra com `quantilica install ibge-sidra`, que instala a distribuição nova e remove a antiga (requer `quantilica-cli >= 0.21.0`). À mão: `uv pip uninstall sidra-fetcher && uv pip install ibge-sidra-fetcher --index https://index.quantilica.com/simple/`.

## Instalação

```bash
# Via CLI unificada (recomendado)
quantilica install ibge-sidra

# Ou como biblioteca no seu projeto
uv add ibge-sidra-fetcher --index https://index.quantilica.com/simple/
```

## CLI Oficial (Ambiente Unificado)

A forma recomendada de exploração via terminal é através da CLI central, que permite varrer o vasto catálogo do IBGE para descobrir o que você precisa:

```bash
# Listar todas as pesquisas (Censo, IPCA, PNAD)
quantilica ibge-sidra list pesquisas

# Descobrir metadados detalhados de uma tabela específica (ex: IPCA 1737)
quantilica ibge-sidra info 1737

# Listar os períodos disponíveis (id, rótulo, frequência e data da última modificação)
quantilica ibge-sidra periods 1620

# Verificar o que mudou sem baixar (plano de freshness por nível)
quantilica ibge-sidra check 1620 -o ./data

# Fazer o dump completo respeitando limites da API
quantilica ibge-sidra sync 1620 -o ./data
```

### Layout do bruto

A partir da 0.13.0, o `sync` grava **um arquivo por consulta** ao endpoint `/values`, com a resposta crua do servidor (sem mesclar e sem NDJSON):

```text
<raiz>/t-<id>/t-<id>_p-<periodo>_f-<formato>_n<nivel>-<locs>_v-<vars>[_c<id>-<cats>...]@AAAAMMDD.json
<raiz>/t-<id>/metadados@AAAAMMDD.json
<raiz>/indice_pesquisas@AAAAMMDD.json
```

- O miolo do nome é o caminho da URL do `/values`; `@AAAAMMDD` é a data de modificação do período no SIDRA (`@00010101` quando a API não informa). Uma revisão do IBGE gera arquivo novo e o antigo fica.
- O frescor é a existência do arquivo com a data da API: o `check` e o `sync` pulam o que já existe.
- Listas longas (nome com mais de 200 caracteres) viram `h` + 8 hex do sha256 da lista ordenada; a lista completa fica em `metadata.parametros` do sidecar `.manifest.json`.
- `metadados@AAAAMMDD.json` e `indice_pesquisas@AAAAMMDD.json` levam a data da coleta e só são regravados quando o sha256 muda.
- O `source_id` e o diretório de saída padrão são `ibge-sidra` (`/data/ibge-sidra`).
- Na leitura, `ibge_sidra_fetcher.reader.iter_dados_tabela(raiz, id)` junta os pedaços de uma tabela.

---

## Cookbook Analítico: IBGE com Polars

O gargalo de uso do SIDRA é criar a sintaxe da URL sem cometer erros. Através da biblioteca Python, nós abstraímos isso com a classe `Parametro`. O exemplo usa Polars, que não é dependência do `ibge-sidra-fetcher`: instale-o à parte com `uv add polars`.

```python
import polars as pl
from ibge_sidra_fetcher.fetcher import SidraClient
from ibge_sidra_fetcher.sidra import Parametro, Formato, Precisao

# 1. Constrói declarativamente a requisição sem sujar as mãos com strings
param = Parametro(
    agregado="1620",              # Série encadeada do índice de volume trimestral (PIB)
    territorios={"1": ["all"]},   # Nível Nacional (1)
    variaveis=[],                 # Código(s) da(s) variável(is) (vazio = todas)
    periodos=[],                  # Todos os trimestres
    classificacoes={},            # Sem quebras adicionais
    formato=Formato.A,
    decimais={"": Precisao.M},
)

# 2. Executa a requisição com proteção de Timeout (60s)
with SidraClient(timeout=60) as client:
    dados_json = client.get(param.url())

# 3. Transforma a lista de registros em um DataFrame analítico
df_pib = (
    pl.DataFrame(dados_json[1:]) # A linha 0 sempre é metadados no SIDRA
    .select(
        pl.col("D3C").alias("Trimestre"),
        pl.col("V").cast(pl.Float64, strict=False).alias("PIB_Trilhoes")
    )
    .drop_nulls()
)

print(df_pib.tail())
```

---

## Extração Assíncrona de Metadados

Para coletar metadados de agregados com muitas localidades, o cliente `async` da Quantilica busca de forma concorrente os metadados, os períodos e as localidades. O download dos dados em si continua no `SidraClient` síncrono:

```python
import asyncio
from ibge_sidra_fetcher.fetcher import AsyncSidraClient

async def coleta_macro():
    """Busca o IPCA e o PIB concorrentemente."""
    async with AsyncSidraClient(timeout=60) as client:
        # Dispara todas as requisições simultaneamente
        ipca, pib = await asyncio.gather(
            client.get_agregado(7060),
            client.get_agregado(1620)
        )
    return ipca, pib

ipca_meta, pib_meta = asyncio.run(coleta_macro())
print(f"PIB suporta {len(pib_meta.periodos)} períodos históricos.")
```

## Engenharia Reversa Automática (Cheat Code)

Achou um gráfico legal no site do SIDRA e quer automatizar a extração no Python, mas não quer escrever o `Parametro` na mão?

Basta copiar a URL do portal web do governo e jogar no decodificador:

```python
from ibge_sidra_fetcher.sidra import parameter_from_url

url = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2265/p/all/d/m"
param = parameter_from_url(url)

print(param.agregado)   # "1737"
print(param.variaveis)  # ["2265"]
```

## Saiba Mais

- **[quantilica-sql](../../fundacoes/quantilica-sql.md#sidra-ibge_sidra)** — Motor SQL unificado que ingere os arquivos baixados pelo `ibge-sidra-fetcher` (substitui o arquivado [sidra-sql](sidra-sql.md)).
- **[Arquitetura do Ecossistema](../../conceitos/arquitetura.md)** — Como as bibliotecas se conectam.
