---
title: Documentar os dados
description: Como manter as páginas de dataset do coletor com quantilica docs check, schema, variaveis e update, do contrato de colunas à verificação em CI.
---

# Documentar os dados

Cada dataset convertido tem uma página em `docs/datasets/<id>.md` no repositório do coletor, publicada pelo site ao lado da página da fonte. Parte dela é escrita à mão; parte é **gerada** — do contrato de colunas e do lake real — e verificada em CI. A norma completa está em [Documentação dos dados](../normas/documentacao-dados.md); este guia é o fluxo de manutenção.

```mermaid
flowchart TD
    A["contratos/id.columns.toml<br/>(fonte dos nomes e tipos)"] --> B["docs variaveis<br/>tabela Variáveis + legenda"]
    C["lake convertido<br/>(schema físico real)"] --> D["docs schema<br/>id.schema.json"]
    B --> E["docs check<br/>estrutura, seções, coerência"]
    D --> E
    E --> F["assert_fetcher_docs nos testes do coletor<br/>(mesma checagem, em CI)"]
    E --> G["docs update<br/>ficha técnica a partir do cabeçalho"]
```

## O fluxo em quatro comandos

```bash
# 1. Tabela "Variáveis" a partir do contrato de colunas
quantilica docs variaveis .

# 2. Esquema de referência a partir do lake convertido
quantilica docs schema exemplo --lake /dados/lake --out docs/datasets

# 3. Ficha técnica (cabeçalho) das páginas
quantilica docs update .

# 4. Conferência completa — a mesma dos testes
quantilica docs check .
```

Todos exigem o extra `docs` da CLI (`quantilica-cli[docs]`) e o repositório do coletor com `docs/datasets/` e `src/<pacote>/contratos/` no lugar. As opções de cada comando estão na [referência da CLI](../referencia/cli.md#docs).

### `docs variaveis` — a tabela sai do contrato

Para cada `<id>.columns.toml` do pacote, (re)escreve a seção “## Variáveis” da página: `Coluna no lake` ← `nome`; `Na fonte` ← `nome_na_fonte` (separados por ` / `); `Tipo` ← tipo em português (`texto`, `inteiro`, `decimal`, `número`, `data`, `data e hora`, `lógico`); `Descrição` e `Unidade / códigos` ← `descricao`/`unidade`; `Período` ← `<id>.schema.json`.

- `--dataset <id>` limita a um dataset (repetível).
- `--check` não grava: sai com `1` se alguma tabela difere do contrato — é o modo certo para CI e para revisar diff antes de aceitar.
- `--legenda` (padrão) também (re)escreve a legenda explicativa derivada do contrato logo abaixo do título da seção; com `--no-legenda`, legenda existente não é tocada.
- O texto livre **antes e depois** da seção é preservado. Consequência: códigos e ressalvas de uma coluna entram no `descricao` do contrato — texto só na página é sobrescrito na próxima regeneração.

### `docs schema` — o esquema de referência sai do lake

Lê o lake convertido e grava `<id>.schema.json` por dataset (colunas presentes por arquivo, partições, tipos físicos). Rode-o **depois** de uma conversão real: ele é a referência contra a qual o `check` confere o contrato. `--dataset` limita a um dataset (repetível).

### `docs update` — a ficha técnica sai do cabeçalho

Reescreve a ficha técnica (tabela inicial) de cada página a partir do cabeçalho YAML dela (fonte, dataset_id, partições, estado no lake). É o comando para quando o cabeçalho muda e a ficha precisa acompanhar — sem tocar no resto da página.

### `docs check` — a conferência

Roda as mesmas verificações do teste `assert_fetcher_docs(strict=...)` do coletor: estrutura e ordem das seções obrigatórias, cabeçalho válido, tabela “Variáveis” coerente com o contrato, `<id>.schema.json` coerente com o lake quando presente, e — para coletores que empacotam contratos — colunas do contrato presentes na referência com `descricao` obrigatória. Sai com `1` em erro; avisos não reprovam.

## Em CI, o mesmo check roda como teste

```python
# tests/test_docs.py do coletor (template já traz)
from quantilica.core.docs import assert_fetcher_docs

def test_paginas_de_dados():
    assert_fetcher_docs(strict=True)  # avisa vira erro no modo estrito
```

Regra prática: **`docs variaveis/check` no dia a dia; o teste é o portão**. Se o `check` acusa tabela divergente, rode `docs variaveis` e revise o diff — nunca edite a tabela gerada à mão, porque a próxima regeneração a sobrescreve e o `--check` volta a falhar.

## Estados da página no lake

O cabeçalho declara o estado do dataset, e a verificação cobra coerência entre estado e lake:

| Estado | Significado |
|---|---|
| `convertido` | Tem Parquet no lake para a versão vigente do bruto |
| `parcial` | Converte parte do bruto (com `lake.falta` declarando o que falta) |
| `so-bruto` | Coletado e preservado, ainda sem conversão |
| `catalogado` | Consta no catálogo/registro, sem bruto local |

## Erros comuns

| Mensagem/sintoma | Causa provável | Correção |
|---|---|---|
| Tabela “Variáveis” difere do contrato | Contrato editado sem regenerar (ou tabela editada à mão) | `docs variaveis .` e revise o diff |
| Coluna do contrato sem `descricao` | Contrato incompleto para publicação | Escreva a `descricao` no TOML e regenere |
| `schema.json` diverge do lake | Lake reconvertido sem rodar `docs schema` | `docs schema <fonte> --lake …` após a reconversão |
| Página fora do padrão de seções | Página antiga ou escrita à mão fora do modelo | Siga o modelo da [norma](../normas/documentacao-dados.md#5-modelo) e rode `docs update` |
| `check` passa local e falha no CI (ou o contrário) | Versões diferentes do extra `docs`/core | Fixe a mesma versão nos dois ambientes (piso de dependência do coletor) |

## Veja também

- [Documentação dos dados](../normas/documentacao-dados.md) — norma completa (estrutura, modelo, verificação, publicação).
- [Contratos de dados](../conceitos/contratos-de-dados.md) — o contrato que alimenta a tabela.
- [Criar um coletor novo](novo-fetcher.md#7-documentar-os-dados) — onde as páginas nascem no template.
- [Referência da CLI](../referencia/cli.md#docs) — opções de cada comando.
