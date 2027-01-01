---
title: Contratos de dados
description: O que são os contratos de dados da Quantilica, como o DataContract tipado em TOML é validado, aplicado pelos motores DuckDB e Polars e registrado no rodapé.
---

# Contratos de dados

Um **contrato de dados** (`DataContract`, do `quantilica-analytics`) é a declaração formal e versionada de *o que um conjunto de dados é*: nomes canônicos das colunas, tipos, nomes que a fonte usa (por era histórica), como o texto bruto deve ser lido (datas, números com vírgula, `R$`, coordenadas) e quanta falha de conversão é tolerada antes de recusar o arquivo.

O princípio que atravessa tudo:

> **O contrato decide; o motor de escrita não adivinha.** O que não casa com nenhuma regra declarada é *falha contada* — vira `null` registrado no rodapé ou derruba a conversão — nunca um palpite silencioso.

Esta página é a explicação didática. A **norma** é a [§9.4 do lake](../normas/lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet); quando as duas divergirem, vale a norma (e o código).

```mermaid
flowchart TD
    A[Arquivo bruto da fonte] --> B["LakeWriter lê tudo como texto<br/>(all_varchar / colunas String)"]
    B --> C["match_columns: casa o cabeçalho<br/>com o contrato (sinônimos, extras, ausentes)"]
    C --> D["sql_clean + sql_parse (DuckDB)<br/>ou polars_clean + polars_parse (Polars)<br/>mesmas regras, dois motores"]
    D --> E["check_failures:<br/>falhas ≤ max_invalid_frac?"]
    E -->|dentro do limite| F["valor ruim vira null,<br/>contado em cast_nulls/cast_report"]
    E -->|acima do limite| G["erro com coluna, contagem<br/>e até 5 exemplos — nada é gravado"]
    F --> H["Parquet tipado + rodapé quantilica.*<br/>contract.sha256, contract.version,<br/>missing_columns, schema_version"]
```

## As três peças e as três “versões”

| Peça | Onde mora | Papel |
|---|---|---|
| `DatasetDescriptor` (`quantilica-core`) | `_dataset.json` | Identidade do dataset no lake: partições, layout, carimbos de contrato. **Sem regra de coluna.** |
| `DataContract` (`quantilica-analytics`) | `<dataset_id>.columns.toml` no fetcher | **Autoridade de colunas**: nomes, tipos, parsing, tolerâncias. |
| `LakeWriter` (`quantilica-analytics`) | `lake_escrita_duckdb.py` / `lake_escrita_polars.py` | Consome o contrato e grava Parquet particionado com rodapé. |

Três números diferentes, fáceis de confundir:

- `layout_version` (hoje `1`): versão do layout Hive físico.
- `schema_version = 2`: versão da *norma de colunas* — marca a era do Parquet tipado/conformado.
- `contract_version`: inteiro **por dataset**, sobe a cada mudança de nome/tipo/domínio daquele contrato.

## Exemplo mínimo completo

Fonte (CSV com `;`, tudo texto):

```csv
DT_COMPTC;VL;FUNDO_EXCLUSIVO
2024-01-31;R$ 1.234,56;S
31/02/2024;2,5;N
-;abc;x
```

Contrato (`exemplo.columns.toml`):

```toml
[dataset]
id = "exemplo"
contract_version = 2
colunas_extras = "erro"
max_invalid_frac = 0.5   # só para o exemplo de 3 linhas; o padrão real é 0.001

[[coluna]]
nome = "data_competencia"
nome_na_fonte = ["DT_COMPTC"]
tipo = "date"
formato = "ymd"
sentinelas = ["-"]

[[coluna]]
nome = "valor"
nome_na_fonte = ["VL"]
tipo = "decimal(18,2)"
separador_decimal = ","
remover_prefixo = ["R$"]

[[coluna]]
nome = "exclusivo"
nome_na_fonte = ["FUNDO_EXCLUSIVO"]
tipo = "bool"
verdadeiro = ["S"]
falso = ["N"]
```

Saída conformada:

| data_competencia | valor | exclusivo | Por quê |
|---|---|---|---|
| 2024-01-31 | 1234.56 | true | parse direto |
| null | 2.50 | false | `31/02/2024` não é `ymd` → falha contada |
| null | null | null | `-` é sentinela (null sem contar falha); `abc` e `x` falham |

Cada falha dentro do limite vira `null` e entra em `quantilica.cast_nulls` no rodapé: `{"data_competencia": 1, "valor": 1, "exclusivo": 1}`. Repare que a sentinela `-` **não** conta como falha nem como valor “tentado”.

## Contrato Python × contrato tipado

Ambos são o mesmo par de dataclasses (`Field`, `DataContract` em `analytics/schema.py`), com semânticas diferentes:

- **Contrato Python** (no código, `Field("valor", pl.Int64)`): só nome/tipo/`required`/`nullable`. O motor apenas confere e casta colunas que **já chegam com o nome do contrato**. É o contrato dos exemplos legados em [`quantilica-analytics`](../fundacoes/quantilica-analytics.md#data-contracts) e em [Padrões de execução](padroes.md).
- **Contrato tipado** (lido de TOML com `DataContract.from_toml`): declara também nomes na fonte por era, como parsear o texto e a tolerância a falhas. Os escritores **renomeiam, parseiam e castam** a fonte bruta. A flag `conformado=True` (só contratos vindos de TOML) é o que roteia os escritores para esse caminho completo.

| | DuckDB | Polars |
|---|---|---|
| `contract=None` | CSV como texto puro, sem contagem | frame como está |
| Contrato Python | `TRY_CAST` por `dtype`; falhas contadas, **sem limite** | só `validate()` (dtype exato, nulidade) — não casta nem renomeia |
| Contrato tipado | `sql_clean`/`sql_parse`, casamento completo, limite aplicado **antes** de gravar | `conform_polars` (parser de texto ou cast direto), limite aplicado |

A assimetria da linha do meio importa: trocar um contrato Python por tipado muda semântica nos dois motores.

## Anatomia do TOML

A seção `[dataset]` aceita exatamente 4 chaves: `id` (obrigatório), `contract_version` (padrão `1`), `colunas_extras` (`"erro"` ou `"manter_normalizada"`, padrão `"erro"`) e `max_invalid_frac` (padrão `0.001`). Cada `[[coluna]]` aceita 30 chaves; o parser exige apenas `nome` e `tipo` — a norma do ecossistema exige também `nome_na_fonte` e `descricao` em contratos reais. Não existe chave TOML para `nullable`: campo lido de TOML é sempre nullable.

Agrupando as chaves de `[[coluna]]` por pergunta:

| Pergunta | Chaves |
|---|---|
| Que nome e que tipo? | `nome` (`^[a-z][a-z0-9_]*$`, ≤63, único, não-reservado); `tipo` (`string`, `int32`, `int64`, `float64`, `decimal(p,s)`, `date`, `timestamp`, `timestamp_utc`, `bool`, `time`) |
| Como acha na fonte? | `nome_na_fonte` (sinônimos por era); `obrigatoria` (a coluna precisa **existir** na fonte) |
| Como lê o texto? | `formato` (obrigatório para `date`/`timestamp`/`time`; lista tentada em ordem); `sentinelas`; `verdadeiro`/`falso`; `separador_decimal`; `separador_milhar`; `remover_prefixo`/`remover_sufixo`; `pivo_ano`; `data_minima`/`data_maxima`; `limpeza`/`tamanho`/`minimo` (só `string`) |
| Quanto erro tolera? | `max_invalid_frac` (sobrescreve o do `[dataset]`) |
| Série anual | `anos = [primeiro, teto]` com `{ano}` em `nome`/`nome_na_fonte` |
| Só documentação | `descricao`, `unidade`, `chave_cruzamento`, `dominio*`, `derivada*` (fora do hash, §Hash e reconversão) |

A tabela completa, chave a chave, está em [Colunas: nomes, tipos, nulos e opções do Parquet](../normas/lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet).

## Validação do contrato

Duas fases, dois estilos:

1. **Estrutural (fail-fast)**, ao ler o TOML: seção ou chave desconhecida, `[dataset]` sem `id`, nenhuma `[[coluna]]`, `nome`/`tipo` não-texto, `tipo` inválido. Erro imediato, com a coluna apontada.
2. **Semântica (agregada)**, em `check_definition()`: junta *todos* os problemas num único `ContratoInvalido`, um por linha. Um `DataContract` construído à mão **não** é validado até chamarem `check_definition()` explicitamente; o caminho TOML sempre valida.

As regras semânticas que mais pegam no dia a dia:

- `nome` fora do padrão, duplicado, ou reservado (`_origem`, `geom_wkb`, `bbox_*`… — reservadas passam direto, não se declaram).
- Sinônimos em disputa: dois `nome_na_fonte` que dobram para a mesma chave só são erro se iguais ignorando caixa (`Q67` × `Q6_7` pode coexistir; o casamento prefere o exato).
- `formato` ausente em `date`/`timestamp`/`time`, nome de formato desconhecido (o erro lista os válidos), ou par ambíguo na mesma lista (`ddmmaa` com `serial_excel`, por exemplo: uma data impossível num sairia como outra data no outro, sem contar como falha).
- `pivo_ano` faltando em formato de ano de 2 dígitos sem default (`dmy2`, `aammdd`…), ou presente sem formato de ano curto.
- `bool` sem `verdadeiro` e `falso` (ou com valores em comum); `limpeza`/`tamanho`/`minimo` em tipo errado ou combinação inválida; decoração (`remover_prefixo`) com literal que engole o número, duplicado, ou prefixo de outro literal.

## Casamento de cabeçalho

Antes de parsear qualquer valor, o cabeçalho da fonte é casado com o contrato (`match_columns` em `lake_tipos.py`):

- **Dobra**: caixa, acentos, espaços e pontuação são ignorados dos dois lados (`DT_COMPTC`, `dt comptc` e `DtComptc` casam com o mesmo sinônimo).
- **Precedência**: um `nome_na_fonte` declarado por outra coluna ganha do nome próprio desta. Exemplo da norma: com `cnpj` e `cnpj_basico` (sinônimo `"CNPJ"`), o cabeçalho `CNPJ` vai para `cnpj_basico`.
- **Extras** (coluna da fonte não declarada e não-reservada): `colunas_extras = "erro"` recusa listando-as; `"manter_normalizada"` mantém como texto com nome snake_case desduplicado.
- **Ausentes**: coluna declarada que a fonte não traz é **omitida** do Parquet e registrada em `quantilica.missing_columns` — ausente é diferente de tudo-nulo, e leitores que unem por nome recompõem o tipo do contrato. Se for `obrigatoria`, a ausência é erro.
- **Reservadas** (`geom_wkb`, `bbox_*`, `_origem`): não são extras nem erro; passam depois das colunas do contrato, com tipo/valor originais (`bbox_*` parseada como `float64`).
- **Partição**: coluna que é chave de partição (`ano`, `mes`…) e tem valores iguais à partição é descartada; se divergir, é gravada como `ano_dado` (com aviso no rodapé) — nada se perde em silêncio.

Duas colunas da fonte casando com a mesma coluna do contrato é erro de desenho, não desempate silencioso.

## Parsers por tipo

As regras são implementadas **duas vezes** — em SQL (`sql_clean`/`sql_parse`, para o DuckDB sobre o CSV lido como texto) e em Polars (`polars_clean`/`polars_parse`) — a partir de tabelas compartilhadas, para os dois motores escreverem o mesmo Parquet (inclusive bit a bit nas coordenadas DMS). Resumo por tipo; o detalhamento normativo está nos links de cada linha.

**Limpeza prévia (todos os tipos).** Trim nas pontas (exceto `string` sem `limpeza`), sentinelas e vazio viram `null`. `remover_prefixo/sufixo` sai depois da checagem de sentinela: no máximo um literal por ponta, caixa exata, sinal antes do prefixo preservado (`-R$ 5 → -5`); literal sozinho é falha, não null.

**`string` e `limpeza`.** `aparar` = trim antes da sentinela. `digitos`: só dígitos — letra no valor é **falha**, nunca descartada (serve a CEP/CPF com máscara). `alfanumerico`: tira a máscara e maiusculiza (serve ao CNPJ alfanumérico). Com `tamanho`, valor só de dígitos é completado com zeros à esquerda; `minimo` barra o completamento curto demais (o CEP `28020` não vira `00028020` fingindo ser completo). Sem `tamanho`, máscara parcial não é barrada — para identificadores, use `tamanho` (e `minimo`). Detalhe em [Limpeza de texto](../normas/lake.md#limpeza-de-texto).

**Números.** A normalização reconhece formas moldadas para `[+-]dígitos[.dígitos]`:

- *Automático* (sem `separador_decimal`): aceita `1.234,56`, `1,234.56`, `1.234.567`, `,64`; mas `1,000`/`15.000` solitários são **ambíguos** (milhar ou decimal?) e contam como falha — declarar o separador resolve.
- *Declarado* `","` ou `"."`: o outro é milhar em grupos de 3.
- *`"ambos"`* (só `float64`/`decimal`): um separador, nunca milhar; `1.234,56` falha.
- *`separador_milhar = "espaco"`*: espaço/NBSP entre grupos de exatamente 3 dígitos (`2 154,00 → 2154`); grupo torto falha.
- *Inteiros*: sem notação científica nem fração não-nula; overflow é falha.
- *`float64`*: científica com o separador da coluna (`2,99E-2`); `nan`/`inf` em texto nunca casam; overflow para infinito falha.
- *`decimal(p,s)`*: sem arredondar — `2,99E-2` falha em `decimal(18,2)` e vale em `decimal(18,4)`.

Ver [Decimal ou float](../normas/lake.md#decimal-ou-float).

**Datas.** O contrato declara o formato; o conversor não adivinha. Famílias principais: `dmy`/`ymd` (incl. compacto), `mdy`, compactos `ddmmaaaa` e os “zero perdido” `dmmaaaa`/`ddmaaaa`, mês-ano virando **dia 1** (`aaaamm`, `mmaaaa`, `mmm-aaaa`), mês por extenso/abreviado (`dmy_mmm4`, `sas_zero`), as de hora obrigatoriamente zerada (`ymd_zero` — hora não-zero é falha, nunca truncada), as de ano curto com `pivo_ano`, e `serial_excel`. Data impossível (`31/02/2024`) é falha. Em [Datas e formatos](../normas/lake.md#datas-e-formatos) está a tabela formato a formato.

**Timestamps e hora.** `iso`, `dmy_hms`, `sas`, família “hora opcional” (sem hora vale meia-noite) e `sas2`; fração até 6 dígitos. Com fuso, o contrato declara `timestamp_utc` (converte para UTC); sem fuso, `timestamp` grava sem converter — e **recusa** offset se ele aparecer. O tipo `time` guarda hora do dia (`hms`, `hm`, `hms_ou_hm`, `hhmm`, `hh`, `hora_h`), hora ≤23.

**Bool.** Só com domínio fechado de dois valores: o contrato lista `verdadeiro`/`falso` e casa sem caixa. Domínio com terceira letra (`x`, `*`) fica `string`.

**Coordenadas DMS.** `float64` com `formato = "dms_lat"/"dms_lon"` (marcas `° ' "` ou espaços) ou `"_dp"` (dois-pontos, sem marcas) lê graus/minutos/segundos como graus decimais, hemisfério **ou** sinal (um dos dois, nunca os dois; letra do eixo errado indica coluna trocada), limites ±90/±180. Resultado bit a bit igual nos dois motores.

## Política de falha

- **Tentado**: valor nem vazio nem sentinela. **Falha**: tentado que não converte, ou convertido fora da faixa plausível.
- **Limite**: `max_invalid_frac` da coluna → do `[dataset]` → padrão **`0.001`** (0,1% dos tentados).
- **Dentro do limite**: o valor vira `null` e a contagem persiste no rodapé — `quantilica.cast_nulls` (`{"col": n}`) e `quantilica.cast_report` (`{"col": {"falhas": n, "tentados": m, "limite": x}}`).
- **Acima do limite**: a conversão falha com coluna, tipo, contagem, fração, até 5 exemplos e dicas contextuais (ex.: “declare `separador_decimal`” para o caso ambíguo). Nada é gravado.
- **`max_invalid_frac = 1.0`** nunca recusa — nem coluna 100% inválida. É a válvula para fonte historicamente suja (no DATASUS, 0,1% recusava 4.918 arquivos), mas com risco explícito: sem recusa, quebra de layout ou formato mal declarado transforma a coluna em nulos contínuos. A norma pede medição prévia das frações e leitura dos rodapés. Detalhe em [Nulos, sentinelas e falha de cast](../normas/lake.md#nulos-sentinelas-e-falha-de-cast).

**Faixa plausível** (`data_minima`/`data_maxima`, só em temporais): pontas inclusivas, comparação por dia. Fora da faixa conta exatamente como falha de parse — inclusive no cast direto de frames já tipados. `data_maxima = "geracao"` é resolvida por arquivo com `DataContract.com_geracao(data)` (a data de geração do bruto); sem data informada, não há limite superior.

## Cast direto de frames já tipados

Quando a fonte chega como frame Polars com colunas **não-texto**, `conform_polars` pode pular o caminho-texto e castar direto — mas conferindo: fonte float para coluna `string` falha sempre (número não é código); inteiros conferem ida-e-volta (pega truncamento e overflow); `decimal` exige exatidão sem arredondar; `time`/`timestamp` rejeitam resto sub-microssegundo; `date` a partir de `Datetime` exige meia-noite sem fuso. Família incompatível (numérico em `date`, por exemplo) recai no caminho texto via cast para `String`. A contabilidade muda: aqui “tentado” é “não-nulo na fonte” (sentinela não existe).

## Escritores e rodapé

- O DuckDB lê o CSV **sempre como texto** (`all_varchar`) e só depois aplica o contrato — inferência precoce destruiria zeros à esquerda. No caminho tipado, `rename`/`required`/etc. são ignorados: o contrato diz tudo.
- CSV com **≥1.000 colunas** é desviado para leitura Polars/PyArrow em lotes (regressão medida do DuckDB em CSVs ultralargos); a conformidade é conferida por lote e o limite, antes de publicar qualquer arquivo.
- A checagem de atualidade (`origin_matches`) roda **antes** de abrir a fonte: bruto igual + versão do contrato igual + hash igual ⇒ arquivo pulado sem custo de leitura.
- Rodapé `quantilica.*` ligado a contratos (só quando não-vazio): `contract.id`, `contract.version` (qualquer contrato); `contract.sha256` e `schema_version="2"` (só tipado); `cast_nulls`, `cast_report`, `missing_columns`, `partition_renamed`. Em arquivos agrupados, esses dados vivem por membro.

## Hash e reconversão

`contract.sha256()` é o SHA-256 de um JSON canônico de **só o que muda o dado**: `id`, `colunas_extras` e `max_invalid_frac` do dataset; por coluna, nome, sinônimos, tipo normalizado, formato, sentinelas, verdadeiro/falso, separador decimal, tolerância, obrigatoriedade e — só quando declarados — limpeza/tamanho/mínimo, decorações, milhar por espaço, pivô, faixa de datas e `anos`.

Ficam **fora** (documentação): `descricao`, `unidade`, `chave_cruzamento` e as chaves de domínio/derivação, além do próprio `contract_version`. A ordem das chaves no TOML não importa; a das colunas, sim.

A reconversão tem **duas travas independentes** — versão do contrato e hash:

- Subir `contract_version` reconverte **sem** mudar o hash.
- Editar regra de parsing **sem** subir a versão também reconverte (o hash diverge) — ele existe exatamente para a mudança semântica esquecida.
- Corrigir `descricao` ou um `dominio` não reconverte nada.

## Série anual

Quando a fonte publica uma coluna por ano, declara-se uma entrada-template:

```toml
[[coluna]]
nome = "valor_ano_{ano}"
nome_na_fonte = ["ANO {ano}"]
anos = [2000, 2099]
tipo = "float64"
separador_decimal = ","
```

`DataContract.resolve(cabeçalho)` expande cada ano presente como coluna declarada à mão, na posição da entrada e em ordem crescente; anos intermediários ausentes aparecem em `missing_columns`; ano que casa o padrão mas está fora de `anos` é erro sob qualquer política de extras. O hash é o da **definição** — ano novo não reconverte arquivos antigos. Armadilha: quem lê `contract.fields` por conta própria recebe o *template*; `validate`/`cast`/conversões para schema exigem o contrato já resolvido. Norma completa em [Série anual](../normas/lake.md#serie-anual).

## Domínios e derivadas: o que documenta × o que muda o dado

- **Domínios** (`dominio`, `dominios_agrupamento`, `dominios_por_epoca`, `dominio_posicao/tamanho`): apontam para tabelas de códigos/rótulos gravadas **como datasets no próprio lake** — a rotulagem é por junção. O motor de escrita **não valida** código contra tabela nenhuma: é documentação/lineagem, por isso fora do hash. Código de “ignorado” (`9`, `999`) é valor de domínio, **não** sentinela. Épocas com intervalos inclusivos resolvem “o código mudou de sentido com o tempo” sem reescrever os fatos. O comando que junta os rótulos é o `quantilica lake rotular` — passo a passo em [Rotular com domínios](../guias/rotular-com-dominios.md).
- **Derivadas** (`derivada = true` + `derivada_de = [...]`, obrigatório junto): marcam proveniência. A lógica de derivação roda no **conversor do fetcher, antes** do contrato — o contrato só documenta. Por ficar fora do hash, corrigir a derivação exige subir a revisão do conversor (ou `--force`).

## Como o fetcher fornece o contrato

O padrão dominante é o arquivo empacotado no pacote do fetcher, em `src/<pacote>/contratos/<dataset_id>.columns.toml`, carregado com cache por `load_packaged_contract(package, dataset_id)` (`lake_comum.py`, via `importlib.resources` — seguro no wheel instalado) e passado como `contract=...` ao `LakeWriter` ou como fábrica no `DatasetSpec` (resolvida uma vez por dataset por execução). O DATASUS é a exceção conhecida: loader próprio porque injeta a data de geração por arquivo para `data_maxima = "geracao"`. TOML embutido em string aparece em testes/benchmarks, não como padrão de produção. A mesma norma que rege o arquivo alimenta a tabela “Variáveis” da [documentação dos dados](../normas/documentacao-dados.md).

## Armadilhas

- **Código como inteiro**: destrói zeros à esquerda (CEP `01001000`) e quebra no CNPJ alfanumérico. Código é `string`, sempre.
- **Bool com domínio aberto**: `S`/`N`/`x` não é bool — é `string` com os três valores.
- **Zeros perdidos sem conferir**: `hh` lendo `16` como `16:00`, ou `dmmaa` lendo 5 dígitos com a leitura errada. Formato de dígitos soltos exige conferência na fonte (a mesma entidade com a data/hora completa em outro arquivo) registrada na `descricao`.
- **Lista de formatos sobreposta**: formatos que leem os mesmos dígitos não ficam na mesma lista (erro de definição) — separar a coluna ou aceitar a falha contada.
- **`max_invalid_frac = 1.0` sem medir**: troca recusa por nulos contínuos; meça as frações no bruto real antes.
- **Ler `contract.fields` de série sem `resolve()`**: você recebe o template `{ano}`, não as colunas.
- **Confundir contrato Python com tipado**: no Polars o Python só valida — quem espera conformação silenciosa está no caminho errado.

## Quando não tipar

Se o texto original carrega informação que o tipo não representa — data parcial (`DTOBITO` do SIM), data misturada com códigos (`DT_MOTCOB`), sentinela de data com significado (`900001`), data sem ano — a coluna fica como `texto_*` e ganha uma **derivada** `data_*` tipada ao lado, nula onde o texto é parcial ou inválido. Tipar à força destruiria informação que a fonte publicou.

## Referências

- Norma: [Colunas: nomes, tipos, nulos e opções do Parquet](../normas/lake.md#94-colunas-nomes-tipos-nulos-e-opções-do-parquet) (e metadados de rodapé/descritor nas §3–§4 da mesma página).
- Contrato Python (`cast`/`validate`): [quantilica-analytics](../fundacoes/quantilica-analytics.md#data-contracts).
- Código: `quantilica/analytics/schema.py` (definição/validação/hash), `lake_tipos.py` (casamento e parsers), `lake_escrita_duckdb.py` / `lake_escrita_polars.py` (escritores), `lake_rodape.py` (rodapé e reconversão).
- Exemplos reais completos: `anp-fetcher` (série anual), `datasus-fetcher` (domínios, épocas, `max_invalid_frac = 1.0`, `"geracao"`) e `cvm-fetcher` (sinônimos por era, CNPJ alfanumérico) — arquivos `*.columns.toml` nos pacotes respectivos.
- Guias: [Migrar para contrato tipado](../guias/migrar-para-contrato-tipado.md) (adoção num dataset já convertido), [Escrever no lake](../guias/escrever-no-lake.md) e [Evolução de layout](schema-drift.md).
