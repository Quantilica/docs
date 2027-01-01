"""Gera blocos de tabelas a partir das fontes irmãs e do registro público.

Três blocos marcados nas páginas são regenerados no build quando a fonte está
acessível; sem ela (build fora do monorepo), o bloco commitado vale como
fallback — mesmo padrão de `hooks/registro.py`.

- `audit-categorias` (guias/lake-maquina-nova.md): categorias de
  `lake_audit_modelo.CATEGORIES` em quantilica-analytics, mais o achado
  `dominio_inexistente`, emitido pela CLI (`lake audit --dominios`).
- `pipelines-contagem` (fundacoes/quantilica-pipelines.md): total e contagem
  por grupo do `manifest.toml` de quantilica-pipelines.
- `pipelines-macro`/`pipelines-setorial`/`pipelines-ibge` (mesma página):
  detalhe por pipeline do manifesto, com saídas lidas dos `transform.toml`.
- `sondas` (status.md): coletores e sondas declaradas do registro público
  (`config.extra.registro_fetchers`, carregado pelo hook do registro).
- `status-editorial` (status.md): linhas de todos os coletores do registro
  fundidas com as observações curadas em `tools/status-observacoes.json`
  (coletor sem observação ganha linha “não verificado”).

As fontes irmãs são localizadas por variável de ambiente
(`QUANTILICA_ANALYTICS_DIR`/`QUANTILICA_PIPELINES_DIR`) ou como vizinhas da
raiz deste repositório de docs (`../quantilica-analytics`, `../quantilica-pipelines`).
"""

from __future__ import annotations

import ast
import json
import logging
import os
import re
import tomllib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
log = logging.getLogger("mkdocs.gerar_tabelas")

_BLOCO = re.compile(
    r"<!-- tabelas:inicio (?P<nome>[\w-]+) -->\n"
    r"(?P<corpo>.*?)"
    r"<!-- tabelas:fim (?P=nome) -->\n",
    re.S,
)

# O que fazer por categoria de auditoria (a coluna "significado" vem do código).
ACOES: dict[str, str] = {
    "parquet_corrompido": "reconverta o dataset com `--force` (suspeite de queda de energia)",
    "membros_divergentes": "reconverta o dataset",
    "sem_proveniencia": "reconverta o dataset",
    "sha256_divergente": "confira se o bruto local está desatualizado; senão, reconverta",
    "origem_sem_bruto": "o bruto local está incompleto — baixe o que falta",
    "origem_superada": "reconverta o dataset a partir da visão nova",
    "origem_fora_do_ledger": "só com `--ledger`: arquivo fora do registro do acervo",
    "versao_duplicada": "reconverta o dataset",
    "sem_parquet": "rode o `build` de novo; se for esperado, registre em `--exceptions`",
    "particao_mista": "reconverta o dataset",
    "tmp_sobrando": "confira que nenhum build está rodando e apague",
    "fora_do_layout": "mova ou apague",
    "leitores": "leia a mensagem do achado",
    "manifesto_divergente": "confira se um build está rodando; rode o build de novo",
    "parquet_fora_do_manifesto": (
        "publique/atualize o manifesto com um build novo ou apague o Parquet órfão"
    ),
    "nome_coluna": "renomeie a coluna no contrato/conversor e reconstrua a fonte",
    "tipo_proibido": (
        "corrija o tipo no contrato (regra por categoria da norma) e reconstrua a fonte"
    ),
    "tipo_instavel": "fixe o tipo no contrato de colunas e reconverta o dataset",
    "cast_nulls_alto": (
        "investigue as falhas de cast (rodapé `cast_report`); corrija formato/contrato e reconverta"
    ),
    "schema_version_ausente": "informativo: reconverta o dataset quando for reconstruir a fonte",
    "dominio_inexistente": (
        "crie/sincronize o dataset de domínio no lake ou corrija o `dominio` no contrato"
    ),
}
_ACAO_PADRAO = "leia a mensagem do achado; se persistir, reconverta o dataset"


def _raiz_irmao(env: str, nome: str) -> Path:
    bruto = os.environ.get(env)
    if bruto:
        return Path(bruto)
    return ROOT.parent / nome


def _esc(texto: object) -> str:
    return str(texto).replace("|", "\\|").replace("\n", " ")


# ---------------------------------------------------------------- auditoria


def categorias_auditoria(raiz: Path) -> list[tuple[str, str, str]] | None:
    """(categoria, significado, ação) de `lake_audit_modelo.CATEGORIES`."""
    caminho = raiz / "src/quantilica/analytics/lake_audit_modelo.py"
    if not caminho.is_file():
        return None
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    for node in arvore.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id != "CATEGORIES" or node.value is None:
                continue
            try:
                mapa = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return None
            linhas = [(cat, str(sig), ACOES.get(cat, _ACAO_PADRAO)) for cat, sig in mapa.items()]
            if "dominio_inexistente" not in mapa:
                linhas.append(
                    (
                        "dominio_inexistente",
                        "`dominio` (ou de agrupamento) declarado no contrato aponta para "
                        "dataset/tabela inexistente no lake (`--dominios`)",
                        ACOES["dominio_inexistente"],
                    )
                )
            return linhas
    return None


def tabela_categorias(linhas: list[tuple[str, str, str]]) -> str:
    corpo = [
        "| Categoria | O que significa | O que fazer |",
        "|---|---|---|",
    ]
    corpo += [f"| `{c}` | {_esc(s)} | {_esc(a)} |" for c, s, a in linhas]
    return "\n".join(corpo) + "\n"


# ---------------------------------------------------------------- pipelines


def contagem_pipelines(raiz: Path) -> tuple[Counter, int, int] | None:
    """(registros por grupo no manifest, nº de registros, nº de transform.toml)."""
    manifesto = raiz / "manifest.toml"
    if not manifesto.is_file():
        return None
    dados = tomllib.loads(manifesto.read_text(encoding="utf-8"))
    pipelines = dados.get("pipelines") or {}
    grupos = Counter(str(conteudo.get("path", "")).split("/")[0] for conteudo in pipelines.values())
    transforms = len(list(raiz.rglob("transform.toml")))
    return grupos, len(pipelines), transforms


def tabela_pipelines(contagem: tuple[Counter, int, int]) -> str:
    grupos, total, transforms = contagem
    ordem = ["macro", "setorial", "ibge", "cross", "marts", "tesouro_direto", "publicacao"]
    corpo = [
        f"Contagem gerada do `manifest.toml` do catálogo: **{total} pipelines registrados** "
        f"e **{transforms} diretórios com `transform.toml`** (um registro pode cobrir "
        "vários pipelines filhos; diretórios desativados usam `transform.toml.disabled`).",
        "",
        "| Grupo (primeiro segmento do caminho) | Registros no `manifest.toml` |",
        "|---|---|",
    ]
    vistos: set[str] = set()
    for nome in ordem:
        if grupos.get(nome):
            corpo.append(f"| `{nome}/` | {grupos[nome]} |")
            vistos.add(nome)
    for nome in sorted(grupos):
        if nome not in vistos:
            corpo.append(f"| `{nome}/` | {grupos[nome]} |")
    return "\n".join(corpo) + "\n"


def _saidas_pipeline(raiz: Path, caminho: str) -> str:
    """Saídas (`schema.nome`) declaradas no `transform.toml` do pipeline."""
    arquivo = raiz / caminho / "transform.toml"
    if not arquivo.is_file():
        return "—"
    dados = tomllib.loads(arquivo.read_text(encoding="utf-8"))
    saidas = []
    for tabela in dados.get("table") or []:
        nome = str(tabela.get("name", "")).strip()
        schema = str(tabela.get("schema", "")).strip()
        if nome:
            saidas.append(f"{schema}.{nome}" if schema else nome)
    return ", ".join(f"`{s}`" for s in saidas) or "—"


def tabelas_detalhe_pipelines(raiz: Path) -> dict[str, str] | None:
    """Blocos macro/setorial/ibge gerados do manifesto + transform.toml."""
    manifesto = raiz / "manifest.toml"
    if not manifesto.is_file():
        return None
    dados = tomllib.loads(manifesto.read_text(encoding="utf-8"))
    pipelines = dados.get("pipelines") or {}

    def por_grupo(grupo: str) -> str:
        corpo = ["| Pipeline | Conteúdo | Saída |", "|---|---|---|"]
        for conteudo in sorted(pipelines.values(), key=lambda c: str(c.get("path", ""))):
            caminho = str(conteudo.get("path", ""))
            if caminho.split("/")[0] != grupo:
                continue
            corpo.append(
                f"| `{caminho}` | {_esc(conteudo.get('description', ''))} "
                f"| {_saidas_pipeline(raiz, caminho)} |"
            )
        return "\n".join(corpo) + "\n"

    temas: dict[str, list[str]] = {}
    # Tema que é o próprio pipeline (ibge/pmc/transform.toml).
    for transform in sorted(raiz.glob("ibge/*/transform.toml")):
        temas.setdefault(transform.parent.name, []).append(transform.parent.name)
    # Tema com filhos (ibge/precos/snipc/transform.toml); um registro do
    # manifesto pode cobrir vários filhos (ex.: ibge_precos).
    for transform in sorted(raiz.glob("ibge/*/*/transform.toml")):
        tema_pai = transform.parent.parent
        if (tema_pai / "transform.toml").is_file():
            continue
        temas.setdefault(tema_pai.name, []).append(transform.parent.name)
    corpo_ibge = ["| Tema | Pipelines |", "|---|---|"]
    for tema in sorted(temas):
        nomes = sorted(set(temas[tema]))
        corpo_ibge.append(
            f"| `ibge/{tema}` ({len(nomes)}) | {', '.join(f'`{n}`' for n in nomes)} |"
        )
    return {
        "pipelines-macro": por_grupo("macro"),
        "pipelines-setorial": por_grupo("setorial"),
        "pipelines-ibge": "\n".join(corpo_ibge) + "\n",
    }


# ---------------------------------------------------------------- sondas


def tabela_sondas(fetchers: list[dict]) -> str:
    com_sonda = [f for f in fetchers if f.get("health_url")]
    corpo = [
        f"Gerado do registro público no build: **{len(fetchers)} coletores**, "
        f"**{len(com_sonda)} com sonda declarada** (`health_url`, usada pelo "
        "`quantilica health`). As observações verificadas à mão continuam na "
        "tabela editorial abaixo.",
        "",
        "| Fonte | Sonda declarada | Cadência |",
        "|---|---|---|",
    ]
    for f in fetchers:
        sonda = f"[{_esc(f['health_url'])}]({f['health_url']})" if f.get("health_url") else "—"
        corpo.append(
            f"| `{_esc(f.get('id', ''))}` — {_esc(f.get('nome', ''))} "
            f"| {sonda} | {_esc(f.get('cadencia', '') or '—')} |"
        )
    return "\n".join(corpo) + "\n"


def observacoes_editoriais() -> list[dict]:
    """Observações curadas de status (`tools/status-observacoes.json`)."""
    caminho = ROOT / "tools" / "status-observacoes.json"
    if not caminho.is_file():
        return []
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return list(dados) if isinstance(dados, list) else []


def tabela_editorial(fetchers: list[dict], observacoes: list[dict]) -> str:
    """Linha por coletor do registro, fundida com as observações curadas."""
    por_id: dict[str, list[dict]] = {}
    for obs in observacoes:
        por_id.setdefault(str(obs.get("id", "")), []).append(obs)
    corpo = [
        "| Fonte | Status editorial | Última verificação | Observações |",
        "|---|---|---|---|",
    ]
    for f in fetchers:
        fid = str(f.get("id", ""))
        entradas = por_id.get(fid) or []
        if not entradas:
            corpo.append(
                f"| **{_esc(f.get('nome', fid))}** (`{_esc(fid)}`) "
                "| ⬜ não verificado | — "
                "| Sem observação editorial registrada; "
                "sondagem sob demanda com `quantilica health` |"
            )
            continue
        for obs in entradas:
            rotulo = str(obs.get("label") or f.get("nome", fid))
            corpo.append(
                f"| **{_esc(rotulo)}** | {_esc(obs.get('status', ''))} "
                f"| {_esc(obs.get('data', '—'))} | {_esc(obs.get('observacao', ''))} |"
            )
    return "\n".join(corpo) + "\n"


# ---------------------------------------------------------------- hook


def _substituir(markdown: str, nome: str, corpo: str) -> str:
    return _BLOCO.sub(
        lambda m: (
            f"<!-- tabelas:inicio {nome} -->\n{corpo}<!-- tabelas:fim {nome} -->\n"
            if m.group("nome") == nome
            else m.group(0)
        ),
        markdown,
    )


def _caminho_da_pagina(page: object) -> str:
    arquivo = getattr(page, "file", None)
    src = getattr(arquivo, "src_path", None) or getattr(arquivo, "src_uri", None)
    if src:
        return str(src).replace("\\", "/")
    return str(getattr(page, "url", "") or "")


def _fetchers_do_registro(config: object) -> list[dict]:
    try:
        extra = config["extra"]  # type: ignore[index]
    except Exception:  # noqa: BLE001 - config de teste mínimo
        return []
    valor = extra.get("registro_fetchers") if hasattr(extra, "get") else None
    return list(valor) if isinstance(valor, list) else []


def on_page_markdown(markdown, page, config, files):
    destino = _caminho_da_pagina(page)
    try:
        if destino.endswith("guias/lake-maquina-nova.md"):
            linhas = categorias_auditoria(
                _raiz_irmao("QUANTILICA_ANALYTICS_DIR", "quantilica-analytics")
            )
            if linhas:
                return _substituir(markdown, "audit-categorias", tabela_categorias(linhas))
        elif destino.endswith("fundacoes/quantilica-pipelines.md"):
            raiz_p = _raiz_irmao("QUANTILICA_PIPELINES_DIR", "quantilica-pipelines")
            contagem = contagem_pipelines(raiz_p)
            if contagem:
                markdown = _substituir(markdown, "pipelines-contagem", tabela_pipelines(contagem))
            detalhes = tabelas_detalhe_pipelines(raiz_p)
            if detalhes:
                for nome, corpo in detalhes.items():
                    markdown = _substituir(markdown, nome, corpo)
            return markdown
        elif destino.endswith("status.md"):
            fetchers = _fetchers_do_registro(config)
            if fetchers:
                markdown = _substituir(markdown, "sondas", tabela_sondas(fetchers))
                observacoes = observacoes_editoriais()
                if observacoes:
                    markdown = _substituir(
                        markdown,
                        "status-editorial",
                        tabela_editorial(fetchers, observacoes),
                    )
            return markdown
    except Exception as exc:  # noqa: BLE001 - bloco commitado vale como fallback
        log.warning("gerar_tabelas: %s — mantendo o bloco commitado", exc)
    return markdown
