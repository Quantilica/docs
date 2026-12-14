---
title: Perguntas frequentes e solução de problemas
description: Respostas curtas sobre instalação, erros de rede e das fontes, retomada de download, lake, memória do DuckDB, nomes que mudam e como relatar um bug.
---

# Perguntas frequentes e solução de problemas

Respostas curtas, conferidas contra o código dos pacotes (`quantilica-cli` 0.35, `quantilica-core` 0.34 e `quantilica-analytics` 0.20, em dezembro de 2026). As mensagens de erro que aparecem aqui são as que o código produz ou que foram reproduzidas; onde a mensagem depende da fonte ou do sistema, a resposta descreve o sintoma em vez de inventar um texto.

Não achou? Veja o [glossário](glossario.md), a [política de dados](politica-de-dados.md) e o [status das fontes](status.md), ou [relate um bug](#relatar-bug).

## Instalação {#instalacao}

### Como instalo a CLI e uma fonte? {#instalar}

Instale a CLI uma vez e, depois, cada fonte sob demanda:

```bash
uv tool install quantilica-cli
quantilica install inmet
quantilica inmet list
```

`quantilica install <fonte>` baixa o coletor do índice da Quantilica e o registra no mesmo ambiente da CLI. `<fonte>` é o id do coletor no [registro público](https://index.quantilica.com/registry.json) (`inmet`, `ibge-sidra`, `datasus`...); apelidos antigos continuam valendo (`sidra` e `ibge` para `ibge-sidra`, `td` para `tesouro-direto`). Para atualizar um coletor, `quantilica uninstall <fonte>` e `quantilica install <fonte>` de novo; o `uv tool upgrade quantilica-cli` atualiza a CLI. Todos os comandos estão na [referência da CLI](referencia/cli.md).

### Por que existe um índice próprio, e quando preciso do `--index-strategy`? {#indice-proprio}

Só o `quantilica-core` e o `quantilica-cli` estão no PyPI. Os coletores, o `quantilica-analytics`, o `quantilica-sql` e o `quantilica-catalog` são publicados no índice `https://index.quantilica.com/simple/` ([Publicação e Release](normas/publicacao.md)). Versões antigas de alguns pacotes continuam congeladas no PyPI.

- **`quantilica install <fonte>`** já cuida disso: consulta o índice da Quantilica antes do PyPI e só instala o que o índice publica. Se você digitar um nome errado, ele recusa em vez de cair no PyPI.
- **Instalando com `uv` direto** (`uv add`, `uv tool install`, `uv pip install`), aponte o índice com `--index https://index.quantilica.com/simple/`; o `uv` consulta esse índice antes do PyPI.
- **`--index-strategy unsafe-best-match`** manda o `uv` escolher a melhor versão entre **todos** os índices, em vez de ficar com a do primeiro que tem o nome do pacote. Os guias a usam por precaução, ao instalar a CLI com o extra `lake` ([exemplo](guias/lake-maquina-nova.md#software)), por causa das versões antigas congeladas no PyPI. Em 2026-12-14, `uv add quantilica-analytics --index ...` e `uv pip install "quantilica-cli[lake]" --index ...` resolveram sem a flag; ela só faz diferença se um pacote existir nos dois índices com versões diferentes. O `unsafe` do nome é do `uv` e avisa que o resolvedor olha todos os índices: use a flag só com índices em que você confia.

### Qual Python e quais sistemas são suportados? {#python-e-sistemas}

Python 3.12 ou superior; a CI roda 3.12, 3.13 e 3.14. Funciona em Linux, macOS e Windows. Alguns detalhes por sistema:

- O `datasus-fetcher` traz uma extensão nativa em Rust, e os wheels do índice cobrem Linux (x86_64 e aarch64), macOS (Intel e Apple Silicon) e Windows x64, para Python 3.12 ou superior. Em outra combinação (Alpine, Python com free-threading), o instalador cai no código-fonte e exige a toolchain Rust.
- O `pdet-fetcher` precisa do binário `7z` no `PATH` para converter os arquivos `.7z` do RAIS e do CAGED.
- No Windows, o `quantilica lake select` recua de hardlink para symlink e, sem permissão de symlink, para cópia; veja [Montar o lake numa máquina nova](guias/lake-maquina-nova.md#hardlink-entre-volumes).

### Preciso do `uv`? {#uv}

Não é obrigatório, mas é o caminho recomendado ([uv](https://github.com/astral-sh/uv)). Sem o `uv` no `PATH`, `quantilica install` usa `pip install --extra-index-url`, que funciona, mas não dá prioridade ao índice da Quantilica sobre o PyPI: a proteção contra um pacote homônimo no PyPI é só parcial. Prefira o `uv`.

### `No such command 'inmet'`: a fonte não está instalada {#fonte-nao-instalada}

O subcomando `quantilica <fonte>` só existe depois de `quantilica install <fonte>`. A resposta do Typer quando a fonte falta é um painel `Error` com esta mensagem:

```text
No such command 'inmet'.
```

Instale com `quantilica install inmet` e confira com `quantilica list-sources`. Se a fonte estava instalada e sumiu depois que o ambiente da CLI foi recriado, rode `quantilica doctor`: ele compara o estado registrado com os plugins instalados e reinstala o que falta.

### `quantilica install` diz que não achou a fonte no índice {#install-nao-achou}

A mensagem real é:

```text
fonte-inexistente-fetcher não foi encontrado no índice da Quantilica (https://index.quantilica.com/simple/)
'fonte-inexistente' foi lido como 'fonte-inexistente-fetcher'.
```

O nome não é um id do registro público. Veja os ids com `quantilica list-sources --remote` ou no [catálogo de fontes](fontes/index.md). Se a mensagem for que o índice "não respondeu", é problema de rede: tente de novo mais tarde.

### `convert requer extras de análise` {#extra-analysis}

`convert` e `pipeline` precisam do extra `analysis` do coletor, que traz o conversor para o lake (Polars, DuckDB e PyArrow). A mensagem do código é `convert requer extras de análise:` seguida do comando certo:

```bash
quantilica install pdet --extra analysis
```

Já `quantilica lake build` e `quantilica lake audit` precisam do `quantilica-analytics`, que vem com o extra `lake` da CLI. Sem ele, os dois avisam que requerem o `quantilica-analytics` e saem com código 1; instale como em [Montar o lake numa máquina nova](guias/lake-maquina-nova.md#software).

### Onde o `sync` grava os arquivos? {#onde-grava}

Sem `-o`, o `sync` grava em `/data/<fonte>` (por exemplo, `/data/inmet`). Se você não pode criar essa pasta, passe um destino seu:

```bash
quantilica inmet sync -o ./dados/inmet
```

## Rede e fontes {#rede-e-fontes}

### O download falhou com 502, 503 ou timeout {#erros-de-rede}

Sites públicos caem, e o cliente do projeto já tenta de novo: 408, 429, 500, 502, 503 e 504 são repetidos com recuo exponencial, 5 tentativas por padrão e 180 s de timeout por requisição no cliente da CLI. Esgotadas as tentativas, o `quantilica-core` levanta um `RetryError` e guarda o último erro como causa; as duas mensagens têm esta forma (o número de tentativas e a URL variam):

```text
Operation failed after 5 attempt(s)
HTTP 502 while fetching <URL>
```

A primeira linha é o erro de tentativas esgotadas e a segunda é a causa, o último status recebido. Rode o mesmo comando mais tarde: o que já foi baixado é pulado. Se o problema persistir, [confira se é da fonte](#erro-da-fonte). Em fonte lenta, aumente o orçamento com as variáveis `QUANTILICA_HTTP_ATTEMPTS`, `QUANTILICA_HTTP_TIMEOUT` (segundos) e `QUANTILICA_HTTP_RETRY_DELAY` (segundos), por exemplo `QUANTILICA_HTTP_TIMEOUT=300`; a lista completa de variáveis está na [referência de variáveis de ambiente](referencia/variaveis-de-ambiente.md).

Em hosts que têm disjuntor configurado, uma sequência de falhas de "host fora do ar" abre o disjuntor e as requisições seguintes são recusadas por um tempo, com `Circuit breaker open for <host>; next probe in <N>s`. Espere o prazo indicado.

### Como sei se o erro é da fonte ou meu? {#erro-da-fonte}

1. Veja o [status das fontes](status.md): é uma tabela com o que foi observado em cada fonte, com data.
2. Rode `quantilica health`: ele faz uma sonda HTTP leve nas fontes que declaram um endereço de sonda no registro (hoje, `bcb-sgs`, `comex`, `ibge-sidra`, `inmet` e `tesouro-direto`) e mostra status HTTP e latência. `--json` dá saída estruturada, `--fail-fast` para na primeira falha e `--timeout` muda o limite por sonda (padrão 5 s). As demais fontes aparecem só na tabela do status. Um código fora de 2xx na sonda pode ser do endereço de teste, não da fonte inteira.
3. Abra a URL no navegador. O `quantilica <fonte> list` mostra as URLs que o `sync` baixaria, e `sync --dry-run` lista o que seria baixado sem baixar.
4. Se a fonte responde e o coletor falha, é bug do coletor: [relate](#relatar-bug).

### O FTP do DATASUS ou do PDET cai {#ftp}

É comum, sobretudo em horário comercial e nas janelas de atualização das fontes ([padrões de instabilidade](status.md#padrões-de-instabilidade-conhecidos)). Reduza o paralelismo (`--threads` no `datasus`, padrão 2; `--workers` nos demais), rode fora do expediente (no DATASUS, evite 22h–5h, janela de atualização do FTP) e repita o comando: o `sync` retoma do que falta.

### `CERTIFICATE_VERIFY_FAILED`: o SSL do INEP e de outras fontes {#ssl}

Alguns servidores públicos não enviam a cadeia de certificados completa. O `download.inep.gov.br`, por exemplo, não envia a CA intermediária, e com o repositório padrão de certificados o download falha com `CERTIFICATE_VERIFY_FAILED` (nota do [README do inep-fetcher](https://github.com/Quantilica/inep-fetcher#nota-sobre-tls)). O comando `curl` acusa o mesmo problema como `unable to get local issuer certificate`. As saídas, da melhor para a pior:

- **`QUANTILICA_CA_BUNDLE`**: aponte para um arquivo PEM com as raízes confiáveis **mais** a intermediária que falta. Ele substitui o repositório padrão, então precisa conter as duas coisas. Quando o arquivo existe, tem precedência sobre a variável abaixo.
- **`QUANTILICA_SSL_VERIFY=0`** (também `false`, `no`, `off`, `disable` ou `disabled`) desliga a verificação. Funciona, mas é decisão explícita sua e deixa a conexão sem proteção contra um servidor falso: use só com fonte pública e confira o que baixou pelo SHA-256 do manifesto. O projeto nunca desliga a verificação por conta própria.

### O BCB SGS dá timeout ou 503 {#bcb-sgs}

O `bcb-sgs` fala com duas partes do BCB: a API JSON de valores e as páginas de metadados, e as duas têm episódios de indisponibilidade que o [status das fontes](status.md) registra por data (502 e 503; a página de metadados chegou a ficar horas fora). Confira o estado com `quantilica health` (o `bcb-sgs` declara sonda), repita mais tarde e, para séries diárias, lembre que a coleta varre ano a ano, então uma série longa faz muitas requisições. Se persistir com a fonte no ar, [relate](#relatar-bug).

### Como retomo um download interrompido? {#retomada}

Rode o mesmo comando de novo. Dois mecanismos agem:

- O cliente HTTP retoma um arquivo interrompido a partir do ponto em que parou, com `Range` e `If-Range`, sem colar duas versões do mesmo arquivo. Se o servidor ignora `Range`, recomeça do zero.
- O `sync` pula o que já está em dia; `--force` baixa tudo de novo. Para ver antes o que falta: `quantilica <fonte> check` compara o remoto com o local sem baixar e, com `--out plano.json`, grava um plano que `sync --from-plan plano.json` executa.

### Como baixo só alguns estados ou regiões? {#regions}

No `datasus`, a opção `--regions` é **repetível**: uma opção por UF (ou `br`).

```bash
quantilica datasus sync sih-rd -o ./dados \
    --start 2020-01 --end 2023-12 \
    --regions sp --regions rj --regions mg --regions es
```

O coletor compara cada valor de `--regions` com a UF do arquivo e não separa vírgulas, então use uma opção por UF. Combine com `--start` e `--end`: o catálogo do DATASUS soma centenas de gigabytes.

## Lake {#lake}

### O lake não é encontrado, ou as views não aparecem {#lake-nao-encontrado}

A raiz do lake sai de `QUANTILICA_LAKE_DIR`; sem ela, de `$QUANTILICA_DATA_DIR/lake`; sem ela, de `$XDG_DATA_HOME/quantilica/lake` ou `~/.local/share/quantilica/lake`. Para ver o que o seu ambiente resolve:

```bash
python -c "from quantilica.core.lake import lake_root; print(lake_root())"
```

Os subcomandos `convert` e `pipeline` aceitam `--lake` para outra raiz, e `quantilica lake audit --lake <dir>` exige uma pasta que exista (`Invalid value for '--lake': dir '<dir>' does not exist.`). Leitura sem dado costuma acusar `Catalog Error: Table with name "exemplo.vendas" does not exist because schema "exemplo" does not exist`: a raiz está vazia ou errada, e o `connect_lake` ainda cria uma pasta `.tmp` nela. Detalhes em [Ler o lake com DuckDB e Polars](guias/consumir-o-lake.md#erro-lake-vazio).

### Falta de memória, ou como limito o DuckDB {#memoria}

O `quantilica-analytics` e o `connect_lake` do `quantilica-sql` leem duas variáveis:

- `QUANTILICA_DUCKDB_MEMORY`: tamanho com unidade (`64GB`, `512MiB`, `80%`);
- `QUANTILICA_DUCKDB_THREADS`: inteiro, 1 ou mais.

Um valor mal escrito é recusado com uma mensagem como `QUANTILICA_DUCKDB_MEMORY='muito' inválido: use tamanho com unidade (ex.: 64GB, 512MiB, 80%)`. No `lake build`, o equivalente são `--memory` e `--threads` **por tarefa**, e o produto `--workers × --memory` precisa caber na máquina. Numa conexão que você abre à mão com `duckdb.connect()` as variáveis não valem: use `SET memory_limit = '8GB'`. No Polars, use `scan_parquet` e `collect(engine="streaming")` ([Parquet + Polars](conceitos/parquet-polars.md)).

### Qual a diferença entre o bruto e o lake? {#bruto-x-lake}

| | Bruto | Lake |
|---|---|---|
| O que é | Os arquivos como a fonte os publica (ZIP, CSV, DBC, JSON...), cada um com seu `.manifest.json` | Parquet particionado em Hive, com nomes de coluna em `snake_case` |
| Versões | Todas, lado a lado, com o carimbo `@AAAAMMDD` no nome; nada se apaga | Só a vigente de cada arquivo |
| Como se gera | `quantilica <fonte> sync` | `quantilica <fonte> convert` ou `quantilica lake build` |
| Para que serve | Preservar, auditar e reprocessar | Analisar com DuckDB, Polars e PyArrow |
| Onde fica | `-o` (padrão `/data/<fonte>`) | `QUANTILICA_LAKE_DIR` ou `--lake` |

Detalhes em [Convenções de Armazenamento](conceitos/storage.md) e [Padronização de Lake Hive](normas/lake.md). Para ler o lake, [Ler o lake com DuckDB e Polars](guias/consumir-o-lake.md).

### A coluna `ano` (ou `mes`) não existe no meu Parquet {#colunas-de-particao}

As colunas de partição ficam no nome das pastas (`ano=2025/`), não dentro do arquivo. Leia o dataset inteiro com `hive_partitioning`; ler um arquivo solto não as traz ([explicação e exemplos](guias/consumir-o-lake.md#erro-colunas-de-particao)).

## Nomes e versões {#nomes-e-versoes}

### Por que os nomes de fontes, pastas e datasets mudam? {#nomes-mudam}

Os identificadores seguem uma norma ([Identificadores de dataset](normas/identificadores.md)): kebab-case, sem período no nome, sem repetir o nome da fonte, uma pasta do bruto por dataset. Quando um fetcher ou um dataset ainda não seguia a norma, o nome foi corrigido, e o identificador público (o do lake e da documentação) vence. Há três tipos de mudança:

- **Id do coletor.** O repositório e a distribuição são `<id>-fetcher`. Quando um id muda, o nome antigo continua como apelido na CLI (`sidra` e `ibge` apontam para `ibge-sidra`).
- **Esquema de nomes do bruto** (pasta, prefixo, `dataset_id`). O fetcher publica o mapa antigo para novo na mesma versão que grava os nomes novos, e a quebra aparece no `CHANGELOG.md` dele. Sem o mapa, a primeira coleta tomaria cada arquivo por conteúdo inédito e baixaria tudo de novo. Aplique o mapa com as funções de `quantilica.core.renames` (`load_rule`, `resolve`, `rewrite_sidecar`) em vez de renomear à mão: o arquivo e o manifesto se movem juntos, e nenhuma versão é apagada ([como a norma descreve](normas/cli-fetchers.md#16-mudar-o-esquema-de-nomes-do-bruto)).
- **Lake.** O nome do Parquet carrega o do arquivo bruto; depois de um renome, o lake da fonte é reconstruído a partir do bruto, em vez de convertido por cima ([Padronização de Lake Hive, seção 10](normas/lake.md#10-trocar-o-layout-do-conversor-ou-renomear-datasets)).

### O bruto tem duas versões do mesmo arquivo. Qual vale? {#versoes}

A de maior carimbo `@AAAAMMDD` (ou `@AAAAMMDDTHHMMSS`). Quando a fonte republica um arquivo, o coletor grava a versão nova ao lado da antiga. `quantilica lake select` monta a visão só com as vigentes, e é dela que o lake é construído. Veja [Versão vigente e viagem no tempo](guias/consumir-o-lake.md#versao-vigente) e o [glossário](glossario.md#vigente).

### Os números mudaram depois que baixei de novo {#valor-mudou}

A fonte pode ter republicado o arquivo sem avisar. Compare o `sha256` dos dois manifestos (`quantilica manifests show <arquivo>`): se diferem, o conteúdo mudou na fonte, e as duas versões estão no bruto. Para reproduzir uma análise antiga, [use o manifesto da época](guias/receitas/time-travel.md).

## Relatar um problema {#relatar}

### Como relato um bug? {#relatar-bug}

1. **Confirme que a fonte está no ar** ([como](#erro-da-fonte)).
2. **Reproduza com a versão mais recente do coletor** (`quantilica uninstall <fonte>` e `quantilica install <fonte>`).
3. **Abra uma issue no repositório público do coletor**: `github.com/Quantilica/<fonte>-fetcher/issues` (por exemplo, `github.com/Quantilica/ibge-sidra-fetcher/issues`). O endereço de cada um está no campo `repo` do [registro público](https://index.quantilica.com/registry.json). Se não souber qual repositório, use o [`Quantilica/.github`](https://github.com/Quantilica/.github/issues) com o modelo **Reportar Bug**, ou **Coletor quebrado** quando a fonte mudou de layout.
4. **Inclua**: a versão do Python e do coletor (`quantilica registry export --json` traz o campo `version` de cada um e `quantilica --version` a da CLI), o comando ou o código que reproduz, a mensagem de erro **completa**, e, quando a fonte mudou, a URL que falhou e o status HTTP.
5. **Vulnerabilidade ou dado sensível não vai em issue pública**: siga a [política de segurança](https://github.com/Quantilica/.github/blob/main/SECURITY.md).

O projeto é mantido em tempo livre; as respostas são em melhor esforço ([suporte](https://github.com/Quantilica/.github/blob/main/SUPPORT.md)). Issues com reprodução clara e completa têm prioridade. Para contribuir com a correção, veja [Contribuir](contribuir.md).

### Quero uma fonte que não existe {#fonte-nova}

Abra uma issue com o modelo **Feature Request / Nova Fonte** em [`Quantilica/.github`](https://github.com/Quantilica/.github/issues), com a URL oficial, o formato (CSV, API, FTP, Excel), a periodicidade e o motivo. Para escrever o coletor você mesmo, siga o guia de [criação de um novo coletor](guias/novo-fetcher.md) e o [Contribuir](contribuir.md).
