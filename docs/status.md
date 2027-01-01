---
title: Status das fontes públicas brasileiras
description: Estado de saúde conhecido das fontes públicas brasileiras consumidas pelos coletores da Quantilica.
---

# Status das fontes oficiais

## O que esta página é

Um snapshot manual das características e instabilidades conhecidas das fontes oficiais brasileiras atendidas pelos coletores da Quantilica. Cada linha registra o que foi observado na data indicada, com uma sondagem pontual (`HEAD` ou `GET` no endereço público da fonte), e não substitui um monitoramento contínuo. Para acompanhar as execuções recentes e o frescor de coleta, consulte também a [página de status em quantilica.com](https://quantilica.com/status). Útil para:

- Confirmar se um erro de fetcher é problema da Quantilica ou downtime do governo.
- Decidir quando vale a pena rodar um pipeline grande.
- Entender padrões de instabilidade de cada fonte.

### Conferir você mesmo: `quantilica health`

O comando `quantilica health` faz sondas HTTP leves (`HEAD`, com recuo para `GET`) nas fontes que declaram um endereço de sonda no [registro público](https://index.quantilica.com/registry.json) e mostra o resultado em tabela ou em JSON:

```bash
quantilica health                 # tabela: fonte, status, código HTTP e latência
quantilica health --json          # saída estruturada
quantilica health --fail-fast     # para na primeira falha e sai com código 1
quantilica health --timeout 10    # segundos por sonda (padrão: 5)
```

Nem toda fonte declara sonda; a tabela gerada abaixo mostra, a partir do registro público, quais declaram (e com qual URL) — as demais aparecem só na tabela editorial. Um código fora de 2xx na sonda pode ser do endereço de teste, não da fonte inteira: confirme no endereço real do coletor.

## Cobertura de sondas (gerada do registro)

<!-- tabelas:inicio sondas -->
Gerado do registro público no build: **34 coletores**, **5 com sonda declarada** (`health_url`, usada pelo `quantilica health`). As observações verificadas à mão continuam na tabela editorial abaixo.

| Fonte | Sonda declarada | Cadência |
|---|---|---|
| `anac` — ANAC - Dados Abertos | — | daily |
| `anatel` — Agência Nacional de Telecomunicações | — | monthly |
| `aneel` — Agência Nacional de Energia Elétrica (ANEEL) | — | daily |
| `anp` — ANP - Dados Estatísticos e Dados Abertos | — | monthly |
| `ans` — Agência Nacional de Saúde Suplementar | — | monthly |
| `antt` — ANTT - Dados Abertos | — | monthly |
| `b3` — B3 - Cotações Históricas e Índices | — | daily |
| `bcb-microdados` — Banco Central - Microdados (SCR, ESTBAN, COSIF, Pix, Focus, juros, agências, meios de pagamento, SICOR) | — | monthly |
| `bcb-sgs` — BCB - Sistema Gerenciador de Séries Temporais (SGS) | [https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json](https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json) | daily |
| `camara` — Câmara dos Deputados - Dados Abertos | — | daily |
| `capes` — CAPES - Pós-Graduação e Teses | — | yearly |
| `comex` — Comércio Exterior (Comex Stat) | [https://balanca.mdic.gov.br/balanca/bd/](https://balanca.mdic.gov.br/balanca/bd/) | monthly |
| `cvm` — CVM - Dados Abertos | — | daily |
| `datasus` — DATASUS - Microdados do SUS | — | monthly |
| `ibge-microdados` — Instituto Brasileiro de Geografia e Estatística (microdados) | — | quarterly |
| `ibge-referencia` — Referências territoriais e classificações do IBGE | — | yearly |
| `ibge-sidra` — IBGE - SIDRA e Agregados | [https://servicodados.ibge.gov.br/api/v3/calendario](https://servicodados.ibge.gov.br/api/v3/calendario) | monthly |
| `inep` — INEP - Microdados da Educação | — | yearly |
| `infosiga` — Infosiga.SP - Sinistros de Trânsito | — | — |
| `inmet` — INMET - Banco de Dados Meteorológicos (BDMEP) | [https://apitempo.inmet.gov.br/estacoes/T](https://apitempo.inmet.gov.br/estacoes/T) | monthly |
| `inpe` — Instituto Nacional de Pesquisas Espaciais - Programa Queimadas | — | daily |
| `ipeadata` — Ipeadata | — | daily |
| `loterias` — Loterias CAIXA | — | irregular |
| `ons` — ONS - Dados Abertos | — | daily |
| `pdet` — MTE/PDET - CAGED e RAIS | — | monthly |
| `pgfn` — PGFN - Dívida Ativa da União e FGTS | — | quarterly |
| `pncp` — Portal Nacional de Contratações Públicas | — | daily |
| `rfb-cnpj` — Receita Federal - Dados Públicos do CNPJ | — | monthly |
| `rtn` — Resultado do Tesouro Nacional (RTN) | — | monthly |
| `siconfi` — Tesouro Nacional - SICONFI (finanças de estados e municípios) | — | monthly |
| `sigtap` — SIGTAP - Tabela de Procedimentos, Medicamentos e OPM do SUS | — | monthly |
| `tesouro-direto` — Tesouro Direto | [https://www.tesourotransparente.gov.br/ckan/api/3/action/package_search?rows=1](https://www.tesourotransparente.gov.br/ckan/api/3/action/package_search?rows=1) | weekdays |
| `transparencia-sp` — Portal da Transparência SP - Remuneração | — | monthly |
| `tse` — TSE - Dados Abertos Eleitorais | — | irregular |
<!-- tabelas:fim sondas -->

## Estado conhecido

<!-- tabelas:inicio status-editorial -->
| Fonte | Status editorial | Última verificação | Observações |
|---|---|---|---|
| **ANAC (`sistemas.anac.gov.br`)** | ✅ estável | 2026-12-14 | Arquivos estáticos; schema razoavelmente consistente (diretório de dados abertos responde 200) |
| **Agência Nacional de Telecomunicações** (`anatel`) | ⬜ não verificado | — | Sem observação editorial registrada; sondagem sob demanda com `quantilica health` |
| **ANEEL (`dadosabertos.aneel.gov.br`)** | ✅ estável | 2026-12-14 | Portal CKAN de dados abertos da ANEEL; `package_list` respondeu 200, mas levou cerca de 9 s |
| **ANP (`gov.br/anp`)** | ✅ estável | 2026-12-14 | Arquivos estáticos; atualizados periodicamente. `GET` na página de dados abertos respondeu; `HEAD` nela devolve 403, então sonde com `GET` |
| **Agência Nacional de Saúde Suplementar** (`ans`) | ⬜ não verificado | — | Sem observação editorial registrada; sondagem sob demanda com `quantilica health` |
| **ANTT (`dados.antt.gov.br`)** | ✅ estável | 2026-12-14 | Portal CKAN de dados abertos de transporte rodoviário e ferroviário; `GET` em `package_list` respondeu 200 |
| **B3 COTAHIST (`bvmf.bmfbovespa.com.br`)** | ✅ estável | 2026-12-14 | Arquivos estáticos anuais; o ZIP de 2025 (cerca de 85 MiB) respondeu 200 com `Last-Modified`, `ETag` e `Accept-Ranges` |
| **BCB Microdados (`www.bcb.gov.br/pda` e `olinda.bcb.gov.br`)** | ✅ estável | 2026-12-14 | APIs/arquivos de SCR, ESTBAN, COSIF e estatísticas Pix. `HEAD` em `bcb.gov.br/pda/desig/scrdata_2024.zip` respondeu 200 e `GET` nos metadados do serviço Olinda também |
| **BCB SGS (`api.bcb.gov.br` + `www3.bcb.gov.br/sgspub`)** | ⚠️ intermitente | 2026-12-14 | Em 2026-12-14 a API JSON de valores respondeu 503 em todas as tentativas da verificação (inclusive pelo `quantilica health`), enquanto `www3.bcb.gov.br/sgspub/` respondeu 200; se persistir, confirme antes de rodar uma coleta grande. Metadados só via scraping HTML (a árvore de grupos é sequencial; a coleta em lote dos metadados aceita `--workers`; a página de metadados pode ficar indisponível por horas, como o 502 de 2026-10-25); séries diárias truncadas (varredura ano a ano) |
| **Câmara dos Deputados (`dadosabertos.camara.leg.br`)** | ✅ estável | 2026-12-14 | Arquivos CSV em `/arquivos` e cota parlamentar em `camara.leg.br/cotas` responderam 200; a API v2 respondeu 200 (numa das sondagens levou cerca de 10 s) |
| **CAPES (`dadosabertos.capes.gov.br`)** | ✅ estável | 2026-12-14 | Portal CKAN da pós-graduação e catálogo de teses; `package_list` respondeu 200 |
| **Siscomex (Comex Stat, `balanca.mdic.gov.br`)** | ✅ estável | 2026-12-14 | `HEAD` em `EXP_2024.csv` respondeu 200, mas só com a verificação do certificado relaxada: o `curl` padrão acusou `unable to get local issuer certificate` (cadeia incompleta no servidor). O host antigo `balanca.economia.gov.br` saiu do ar; o fetcher usa `balanca.mdic.gov.br`. Arquivo inexistente devolve 206 com código PHP, não 404: validar o conteúdo. Arquivos GB |
| **CVM Dados Abertos (`dados.cvm.gov.br`)** | ✅ estável | 2026-12-14 | Diretório de dados responde 200; cada grupo é um conjunto de CSV/ZIP |
| **DATASUS FTP (`ftp.datasus.gov.br`)** | ⚠️ intermitente | 2026-12-14 | Cai frequentemente em horário comercial; reduzir `--threads` (FTP alcançável na verificação) |
| **Instituto Brasileiro de Geografia e Estatística (microdados)** (`ibge-microdados`) | ⬜ não verificado | — | Sem observação editorial registrada; sondagem sob demanda com `quantilica health` |
| **IBGE Agregados v3 (`servicodados.ibge.gov.br`)** | ✅ estável | 2026-12-14 | `GET` em `/api/v3/agregados` respondeu 200; `HEAD` nesse endereço devolve 500, então sonde com `GET`. Janelas curtas de 502 em manutenção |
| **IBGE Localidades e malhas (`servicodados.ibge.gov.br`)** | ✅ estável | 2026-12-14 | Usada pelo `ibge-referencia-fetcher`. `GET` em `/api/v1/localidades/estados` e em `/api/v3/malhas/estados/35` respondeu 200 |
| **IBGE SIDRA (`apisidra.ibge.gov.br`)** | ✅ estável | 2026-12-14 | `GET` em `/values/...` respondeu 200. Rate limit não documentado; preferir horário não-comercial |
| **INEP (`download.inep.gov.br`)** | ⚠️ não confirmado | 2026-12-14 | A verificação falhou outra vez na cadeia do certificado SSL (`unable to get local issuer certificate`); com a verificação relaxada, o diretório `/microdados/` respondeu 403 (pode ser bloqueio a cliente sem navegador). Em 2026-10-13 a conexão havia sido reiniciada pelo servidor. Arquivos muito grandes, preferir download particionado. Revalidar antes de tratar como indisponível |
| **Infosiga.SP (`infosiga.detran.sp.gov.br`)** | ✅ estável | 2026-12-14 | Dados de sinistros de trânsito do Detran-SP; a página do portal respondeu 200 |
| **INMET BDMEP** | ⚠️ intermitente | 2026-12-14 | `HEAD` no ZIP de 2024 respondeu 200 e `GET` em `apitempo.inmet.gov.br/estacoes/T` também. ZIPs por ano; latin-1; valores `-9999`. Em 2026-10-25, uma coleta de madrugada baixou os 27 ZIPs (1,9 GB) em cerca de 11 min, mas à noite o portal reiniciou conexões de `curl` e `urllib` e um ZIP de 91 MB levou 7 min 40 s pelo cliente do fetcher |
| **INPE Queimadas (`dataserver-coids.inpe.br`)** | ✅ estável | 2026-12-14 | Servidor com listagem de diretório dos CSV de focos; a listagem respondeu 200 |
| **Ipeadata (`ipeadata.gov.br`)** | ✅ estável | 2026-12-14 | API OData v4 com séries macroeconômicas, regionais e sociais do Ipea; `GET` em `/api/odata4/Metadados` respondeu 200 (por HTTP e por HTTPS) |
| **Loterias CAIXA (`loterias.caixa.gov.br`)** | ✅ estável | 2026-12-14 | Resultados históricos das modalidades da Caixa Econômica Federal; o portal e a API de resultados responderam 200 |
| **ONS (`dados.ons.org.br`)** | ✅ estável | 2026-12-14 | Portal CKAN/S3 do Operador Nacional do Sistema Elétrico; `package_list` e a raiz do bucket de dados responderam 200 |
| **PDET FTP (`ftp.mtps.gov.br`)** | ⚠️ intermitente | 2026-12-14 | Cai com frequência (FTP alcançável na verificação: listagem de `/pdet/microdados/` respondeu); a velocidade oscila de dezenas a centenas de KB/s por conexão (em 2026-10-25, um CAGED de 51 MB levou 1 min 46 s); CAGED schema diferente em 2020+ |
| **PGFN (`dadosabertos.pgfn.gov.br`)** | ✅ estável | 2026-12-14 | Dados abertos da Dívida Ativa da União e FGTS; a raiz respondeu 200 |
| **Portal Nacional de Contratações Públicas** (`pncp`) | ⬜ não verificado | — | Sem observação editorial registrada; sondagem sob demanda com `quantilica health` |
| **RFB CNPJ (`arquivos.receitafederal.gov.br`)** | ⚠️ intermitente | 2026-12-14 | Em 2026-12-14 os primeiros `HEAD` estouraram 30 s sem resposta; minutos depois a raiz respondeu 302 e o link público de compartilhamento 200, em menos de 1 s. Em 2026-10-13 o `HEAD` respondia 200 com suporte a `Range`, mas cada requisição levava cerca de 20 s. Referência de 2026-09: 37 ZIPs, 7,8 GB compactados e 28,7 GB descompactados (soma lida do diretório central dos ZIPs). Atualizada mensalmente. Use timeouts folgados e deixe o retry agir |
| **Tesouro Transparente CKAN** | ✅ estável | 2026-12-14 | `GET` em `package_search` e `package_show` (RTN) respondeu 200; `HEAD` em `package_list` devolve 404, então sonde com `GET`. Dataset com timestamp no nome |
| **Tesouro Nacional RTN** | ✅ estável | 2026-12-14 | `GET` no `package_show` do CKAN do RTN respondeu 200. Excel multi-aba publicado mensalmente |
| **SICONFI (`apidatalake.tesouro.gov.br`)** | ✅ estável | 2026-12-14 | API do Tesouro Nacional (não há download em lote); `GET` em `/ords/siconfi/tt/entes` e em `/dca` respondeu 200 |
| **SIGTAP (`sigtap.datasus.gov.br`)** | ✅ estável | 2026-12-14 | Tabela unificada de procedimentos, medicamentos e OPM do SUS por competência; a página de download respondeu 200 (por HTTP) |
| **Tesouro Direto** (`tesouro-direto`) | ⬜ não verificado | — | Sem observação editorial registrada; sondagem sob demanda com `quantilica health` |
| **Transparência SP (`transparencia.sp.gov.br`)** | ✅ estável | 2026-12-14 | Portal da Transparência do Estado de São Paulo (remuneração de servidores); a raiz respondeu 200 |
| **TSE ODSele (`cdn.tse.jus.br`)** | ⚠️ não confirmado | 2026-12-14 | Listagem do diretório respondeu 403 (`HEAD` e `GET`); pode ser bloqueio a clientes sem navegador. O portal `dadosabertos.tse.jus.br` respondeu 200. Revalidar antes de tratar como indisponível |
<!-- tabelas:fim status-editorial -->

**Legenda:**
- ✅ **Estável** — respondeu à sondagem da data indicada e funciona sem intervenção; eventuais 502 curtos são normais.
- ⚠️ **Intermitente** — cai algumas vezes por semana, mas se recupera; retry resolve.
- ⚠️ **Não confirmado** — a sondagem da data falhou ou foi recusada por motivo que pode ser do cliente (certificado, bloqueio, timeout); revalide antes de tratar como indisponível.
- 🔴 **Fora do ar** — indisponibilidade estendida (mais de 24h).
- ⬜ **Não verificado** — fonte incorporada ao catálogo, aguardando verificação manual nesta tabela (hoje nenhuma).

## Padrões de instabilidade conhecidos

### Horário comercial brasileiro (9h–18h BRT)

A maioria das fontes governamentais tem mais incidentes nesse intervalo. Se possível, agende pipelines pesados para madrugada ou fim de semana.

### Janelas de manutenção

- **IBGE:** sem janela fixa pública; aparecem `502` por 5–30 minutos sem aviso.
- **DATASUS:** atualizações de microdados costumam acontecer entre 22h e 5h, com FTP inacessível.
- **Tesouro:** publicação de novos relatórios às vezes coincide com pico de tráfego.

### Republicações silenciosas

Várias fontes republicam arquivos antigos sem mudar o nome. O manifesto SHA-256 da Quantilica detecta isso automaticamente — veja [Proveniência](conceitos/proveniencia.md#detecção-de-mudança-silenciosa).

## Reportar um problema

Encontrou uma fonte fora do ar que esta página marca como estável (ou o contrário)?

- Abra issue em [github.com/Quantilica/.github](https://github.com/Quantilica/.github/issues) com o template `Bug Report`.
- Inclua a URL exata, mensagem de erro e horário aproximado em UTC ou BRT.

---

*A data de cada linha é a da última verificação daquela fonte. As observações moram em `tools/status-observacoes.json` (uma entrada por verificação, pelo id do coletor) e a tabela é gerada no build a partir do registro público — coletor novo aparece como ⬜ não verificado até a primeira observação, sem cadência fixa. Para uma checagem sob demanda use `quantilica health`. A data de edição da página aparece no rodapé. Divergências, reporte como descrito acima.*
