# Quantilica — Documentação

Portal público da Quantilica (`docs.quantilica.com`), construído com [ProperDocs](https://properdocs.org/) (continuação do MkDocs 1.x) e o tema [Material](https://squidfunk.github.io/mkdocs-material/). O `mkdocs` 1.6.1 segue instalado só como dependência do tema e dos plugins; o build usa `properdocs`.

## Desenvolvimento local

```bash
uv sync
uv run properdocs serve
```

As URLs antigas (`concepts/`, `cookbook/`, `personas/` e as pastas de domínio na raiz) continuam funcionando por redirecionamento (`mkdocs-redirects`). Depois de mover uma página, adicione-a em `redirect_maps` (em `properdocs.yml`) e confira com:

```bash
uv run properdocs build -d site && uv run python tools/check_redirects.py site
```

### Coletores vêm do registro

A seção de coletores (navegação, tabela de `fontes/index.md`, redirects de renomes e importação dos dados) é gerada pelo hook `hooks/registro.py` a partir do registro público (`https://index.quantilica.com/registry.json`). O build e as guardas em `tools/` falham se o registro não carregar. Para trabalhar sem rede, aponte um registro local: `REGISTRO_LOCAL=/caminho/registry.json`.

- Coletor novo ou renomeado: ajuste o registro (`docs_pasta`, `historico`) e crie a página `fontes/<docs_pasta>/<distribuição>.md`. `tools/check_pages.py` confere páginas e registro nos dois sentidos.
- Só os textos de apresentação (título do grupo, "Fonte oficial", ordem) ficam em `extra.fontes_grupos` do `properdocs.yml`.
- Os blocos entre `<!-- registro:inicio ... -->` e `<!-- registro:fim ... -->` são regerados no build; para reescrever os arquivos: `uv run python hooks/registro.py --escrever`.

O site local sobe em `http://127.0.0.1:8000/`; a versão publicada fica em `https://docs.quantilica.com/`.

## Estrutura

```
docs/
├── docs/                  # conteúdo (Markdown)
│   ├── index.md           # hero e narrativa de abertura
│   ├── quickstart.md      # 5 minutos para o primeiro dado
│   ├── fontes/            # uma pasta por domínio (ibge, tesouro, saude, ...) e uma página por coletor
│   ├── fundacoes/         # núcleo, camada analítica, CLI, catálogo
│   ├── guias/             # perfis/ (por onde começar) e receitas/ (cruzamentos passo a passo)
│   ├── conceitos/         # arquitetura, princípios, preservação histórica, proveniência e armazenamento
│   ├── normas/            # normas de contribuição (referência)
│   └── status.md roadmap.md changelog.md
├── overrides/             # extensões do tema Material
│   ├── main.html          # meta tags Open Graph / Twitter
│   └── partials/integrations/analytics/custom.html # analytics (consent-aware)
├── hooks/registro.py      # navegação, tabelas e redirects dos coletores, do registro público
├── tools/                 # guardas: check_pages.py (páginas × registro) e check_redirects.py
└── properdocs.yml
```

## O que nunca entra neste site (privacidade)

Este repositório é público. Documenta apenas contratos públicos: instalação,
CLI, schemas, pipelines declarativos e conceitos. Nunca publique aqui
planejamento interno, conhecimento operacional interno, autenticação ou
documentos internos de aplicações, infraestrutura e rotinas de produção,
credenciais, tokens ou URLs internas. Em exemplos de configuração, use sempre
placeholders (`<senha>`) em vez de valores reais.

O workflow `public-hygiene` confere todos os arquivos de texto versionados (`docs/`, `benchmarks/`, `tools/`, `hooks/`, `overrides/`, `properdocs.yml`, `.gitignore` e os workflows) e as mensagens de commit dos PRs contra uma lista de termos internos mantida fora do repositório; veja [Padronização de CHANGELOG.md](docs/normas/changelog.md#51-o-que-um-changelog-nunca-cita).

## Open Graph e cards sociais

A configuração padrão emite tags `og:*` e `twitter:*` básicas via `overrides/main.html`, usando a `description` do front-matter de cada página e a imagem em `docs/assets/og-image.png`.

Para gerar **cards Open Graph automáticos por página** (com título, descrição e logo), ative o plugin `social` do Material:

```bash
uv add "mkdocs-material[imaging]"
```

Depois descomente o bloco `- social:` em `properdocs.yml`. Esse plugin requer Cairo e Pango no sistema (no Windows, geralmente via MSYS2 ou WSL).

### `og-image.png`

Coloque em `docs/assets/og-image.png` uma imagem 1200×630 com o logo e a tagline da Quantilica. Esse é o fallback usado quando o plugin `social` não está ativo.

## Padrões editoriais

- Idioma: português brasileiro. Identificadores, flags de CLI e nomes de função permanecem em inglês.
- Sem emoji decorativo em títulos e prosa.
- Toda página nova deve ter front-matter com `title` e `description` para SEO e Open Graph.
- Veja [Padrões de Escrita](docs/normas/escrita.md) para o padrão de READMEs dos repositórios.
