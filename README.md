# Quantilica — Documentação

Portal público da Quantilica (`docs.quantilica.com`), construído com [ProperDocs](https://properdocs.org/) (continuação do MkDocs 1.x) e o tema [Material](https://squidfunk.github.io/mkdocs-material/). O `mkdocs` 1.6.1 segue instalado só como dependência do tema e dos plugins; o build usa `properdocs`.

## Desenvolvimento local

```bash
uv sync
uv run properdocs serve
```

O site local sobe em `http://127.0.0.1:8000/`; a versão publicada fica em `https://docs.quantilica.com/`. O build baixa o registro público dos coletores e a documentação dos dados de cada fetcher (ver abaixo), então precisa de rede; as variáveis de ambiente abaixo permitem trabalhar com cópias locais.

### Testes, estilo e build completo

O que o CI roda antes de publicar, na mesma ordem:

```bash
uv run ruff check . && uv run ruff format --check .   # estilo (só Python)
uv run pyright                                         # tipos de hooks/ e tools/
uv run pytest -q                                       # tests/, sem rede
uv run python tools/check_pages.py --importadas        # front-matter, modelo das páginas e registro
uv run properdocs build --strict                       # o site (em site/)
uv run python tools/check_site.py site                 # llms.txt, sitemap, robots, 404.html
uv run python tools/check_redirects.py site            # URLs antigas
```

As guardas de `tools/` rodam de qualquer diretório. O build com `--strict` falha em qualquer aviso: link quebrado, página fora da navegação (`validation.omitted_files: warn`), âncora inexistente. Os cards Open Graph (plugin `social`) exigem Cairo e Pango no sistema (no Debian/Ubuntu: `libcairo2-dev libfreetype6-dev libffi-dev libjpeg-dev libpng-dev`) e deixam o build em 1 a 2 minutos.

As URLs antigas (`concepts/`, `cookbook/`, `personas/` e as pastas de domínio na raiz) continuam funcionando por redirecionamento (`mkdocs-redirects`). Depois de mover uma página, adicione-a em `redirect_maps` (em `properdocs.yml`) e confira com:

```bash
uv run properdocs build -d site && uv run python tools/check_redirects.py site
```

### Variáveis de ambiente do build

| Variável | Efeito |
|---|---|
| `REGISTRO_LOCAL` | caminho de um `registry.json` local (build sem baixar o registro). O CI baixa o registro uma vez (`uv run python hooks/registro.py --baixar registry.json`) e aponta esta variável para o arquivo, de modo que `check_pages`, o build e `check_redirects` leiam a mesma cópia. |
| `REGISTRO_URL` | outra URL do registro (padrão: o índice público). |
| `REGISTRO_TENTATIVAS`, `REGISTRO_ESPERA` | tentativas (3) e espera inicial em segundos (1, dobra a cada falha) ao baixar o registro. |
| `DADOS_FETCHERS_LOCAL` | pasta com cópias locais dos repositórios dos fetchers (`<pasta>/<fonte>-fetcher/docs`), para prévia de documentação ainda sem release; não usa rede. |
| `DADOS_FETCHERS_STRICT` | `1`: o build falha se a documentação de algum fetcher não puder ser lida (é o que o CI usa). Sem ela, avisa e publica sem os dados daquele fetcher. |

### Coletores vêm do registro

A seção de coletores (navegação, tabela de `fontes/index.md`, redirects de renomes e importação dos dados) é gerada pelo hook `hooks/registro.py` a partir do registro público (`https://index.quantilica.com/registry.json`). O build e as guardas em `tools/` falham se o registro não carregar. Para trabalhar sem rede, aponte um registro local (`REGISTRO_LOCAL`, acima).

- Coletor novo ou renomeado: ajuste o registro (`docs_pasta`, `historico`) e crie a página `fontes/<docs_pasta>/<distribuição>.md`. `tools/check_pages.py` confere páginas e registro nos dois sentidos.
- Só os textos de apresentação (título do grupo, "Fonte oficial", ordem) ficam em `extra.fontes_grupos` do `properdocs.yml`.
- Os blocos entre `<!-- registro:inicio ... -->` e `<!-- registro:fim ... -->` são regerados no build; para reescrever os arquivos: `uv run python hooks/registro.py --escrever`.

### Documentação dos dados vem dos fetchers

O hook `hooks/dados_fetchers.py` importa, para cada coletor do registro, a pasta `docs/` do repositório do fetcher na última tag `vX.Y.Z` (norma em `docs/normas/documentacao-dados.md`) e a publica ao lado da página do coletor, em `fontes/<pasta>/<coletor>/dados/`. As tags saem de `git ls-remote` e os clones são rasos e esparsos (só `docs/`), em paralelo, em `.cache/dados-fetchers/<repo>@<tag>`; ao fim de cada build o que não é da tag corrente é apagado. Nas páginas importadas, "Editar esta página" leva ao arquivo do repositório do fetcher no ramo principal (numa tag o GitHub não oferece o editor; o conteúdo publicado continua sendo o da tag lida), e a data de revisão do git (que seria a do build) não aparece.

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
│   ├── assets/            # logo, fontes (fonts/, com a licença), gráficos (generated/) e a mascote
│   ├── styles/            # tokens do QDS, fonts.css e ajustes do tema
│   └── status.md roadmap.md changelog.md
├── overrides/             # extensões do tema Material
│   ├── main.html          # JSON-LD, fontes locais e MathJax sob demanda (só com fórmula na página)
│   ├── 404.html           # página 404 (o Pages serve /404.html; por isso não é um .md)
│   └── partials/          # rodapé e analytics (consent-aware)
├── hooks/
│   ├── registro.py        # navegação, tabelas e redirects dos coletores, do registro público
│   ├── dados_fetchers.py  # documentação dos dados importada dos repositórios dos fetchers
│   └── llms_txt.py        # gera /llms.txt a partir da navegação
├── tools/                 # guardas e utilitários (rodam de qualquer diretório)
│   ├── check_pages.py     # front-matter, modelo das páginas e páginas × registro
│   ├── check_redirects.py # URLs antigas no site construído
│   ├── check_site.py      # llms.txt, sitemap, robots e 404.html no site construído
│   ├── gera_logo_header.py# logo.png -> logo-header.png e logo-*.webp
│   └── sync_qds.py        # tokens do QDS e mascote copiados do design system (trava: qds.lock.json)
├── tests/                 # pytest: funções puras dos hooks e das guardas, sem rede
├── benchmarks/            # medições que geram os gráficos de conceitos/parquet-polars.md
└── properdocs.yml
```

Dependências: `uv.lock` é versionado; o grupo `dev` (pytest, ruff, pyright) entra no `uv sync`.

## O que nunca entra neste site (privacidade)

Este repositório é público. Documenta apenas contratos públicos: instalação,
CLI, schemas, pipelines declarativos e conceitos. Nunca publique aqui
planejamento interno, conhecimento operacional interno, autenticação ou
documentos internos de aplicações, infraestrutura e rotinas de produção,
credenciais, tokens ou URLs internas. Em exemplos de configuração, use sempre
placeholders (`<senha>`) em vez de valores reais.

O workflow `public-hygiene` confere todos os arquivos de texto versionados (`docs/`, `benchmarks/`, `tools/`, `hooks/`, `overrides/`, `properdocs.yml`, `.gitignore` e os workflows) e as mensagens de commit dos PRs contra uma lista de termos internos mantida fora do repositório; veja [Padronização de CHANGELOG.md](docs/normas/changelog.md#51-o-que-um-changelog-nunca-cita).

## Cards sociais, fontes e fórmulas

- **Open Graph:** o plugin `social` do Material gera um card por página (título, descrição e logo) e emite as tags `og:*` e `twitter:*`; não há imagem de reserva.
- **Fontes:** Inter, Inter Tight e JetBrains Mono (subconjunto latino, licença OFL em `docs/assets/fonts/LICENSE.txt`) saem do próprio site (`docs/styles/fonts.css`); nenhuma fonte é buscada em terceiros.
- **Fórmulas:** o MathJax é carregado sob demanda, no navegador: a cada página (inclusive na navegação instantânea, que não reexecuta os scripts de fora do conteúdo) o `overrides/main.html` procura `.arithmatex` (saída do `pymdownx.arithmatex`) e, só então, injeta o MathJax uma vez e compõe as fórmulas. Em bloco use `$$` no início da linha; em linha use `\(...\)`. O `$...$` em linha não é fórmula (confundia-se com "R$ ... R$" nos textos dos dados).
- **Terceiros carregados:** o analytics só roda depois do consentimento de cookies, mas duas bibliotecas vêm de CDN, sem passar pelo consentimento, e só nas páginas que precisam delas: o MathJax 3.2.2 (jsDelivr, com `integrity` SRI) nas páginas com fórmulas e o Mermaid (carregado pelo próprio tema Material, a partir do unpkg) nas páginas com diagramas. Ambos expõem o IP do visitante ao CDN. Se isso deixar de ser aceitável, a saída é servir os dois pelo próprio site (`docs/assets/`).
- **Logo:** `docs/assets/logo-header.png` (96 px, cabeçalho) e `logo-{160,320,480}.webp` (página inicial) são gerados de `logo.png` por `uv run python tools/gera_logo_header.py`; rode de novo quando o logo mudar.

## Padrões editoriais

- Idioma: português brasileiro. Identificadores, flags de CLI e nomes de função permanecem em inglês.
- Sem emoji decorativo em títulos e prosa.
- Toda página nova deve ter front-matter com `title` e `description` para SEO e Open Graph.
- Veja [Padrões de Escrita](docs/normas/escrita.md) para o padrão de READMEs dos repositórios.
