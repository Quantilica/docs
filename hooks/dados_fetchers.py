"""Importa a documentação dos dados dos fetchers para o site.

Norma: docs/normas/documentacao-dados.md. Cada fetcher guarda em `docs/` a
documentação dos dados que baixa (README.md, datasets/<id>.md e
datasets/<id>.schema.json). O site lê esses arquivos do repositório do fetcher,
na tag da última versão lançada, e os publica ao lado da página do coletor:

    <destino>/index.md              <- docs/README.md
    <destino>/datasets/<id>.md      <- docs/datasets/<id>.md
    <destino>/datasets/<id>.schema.json

Os fetchers a importar saem do registro público (hooks/registro.py): todo
coletor com página no site é tentado, e os que não têm `docs/README.md` na
última tag (ainda sem a documentação dos dados) ficam de fora sem aviso. A página do
coletor vira uma seção da navegação, com "Dados" e um item por dataset.

As tags saem de `git ls-remote` e os clones são rasos e esparsos (só `docs/`),
tudo em paralelo (um repositório que sirva a mais de um coletor é clonado uma só
vez). Os clones ficam em `.cache/dados-fetchers/<repo>@<tag>`, escritos antes em
uma pasta temporária única; ao fim de cada build o que não é da tag corrente é
apagado.

Em cada página importada o link "editar" aponta para o arquivo do repositório do
fetcher no ramo principal (numa tag o GitHub não deixa editar), embora o conteúdo
publicado seja o da tag lida; a data de revisão do git (que seria a do build) não
é exibida.

Variáveis de ambiente:
    DADOS_FETCHERS_LOCAL   pasta com cópias locais dos repositórios (prévia de
                           alterações ainda sem release); não usa rede.
    DADOS_FETCHERS_STRICT  "1": falha o build se um fetcher não puder ser lido
                           (padrão no CI). Sem ela, avisa e publica sem os dados.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from properdocs.structure.files import File

log = logging.getLogger("properdocs.hooks.dados_fetchers")

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "dados-fetchers"
ORG_URL = "https://github.com/Quantilica"
PARALELISMO = 8
_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
# Datas do plugin git-revision-date-localized: só valem para páginas deste repositório.
_DATAS_GIT = ("git_revision_date_localized", "git_creation_date_localized")


@dataclass
class Importado:
    """Documentação dos dados de um coletor, lida do repositório do fetcher."""

    entrada: dict
    tag: str
    arquivos: list[tuple[str, str | Path]]  # (src_uri no site, conteúdo texto | Path binário)
    nav: list
    edicoes: dict[str, str] = field(default_factory=dict)  # src_uri -> URL de edição


_importados: list[Importado] = []
_edicoes: dict[str, str] = {}
_lidos: dict[str, str] = {}  # repo -> tag lida neste build (o que o cache deve manter)


def _strict() -> bool:
    return os.environ.get("DADOS_FETCHERS_STRICT") == "1"


def _git(*args: str, timeout: int) -> str:
    """Roda `git` com argumentos fixos e devolve a saída padrão."""
    return subprocess.run(  # noqa: S603 - lista de argumentos, sem shell; repositório validado
        ["git", *args],  # noqa: S607 - o git do PATH é o pretendido
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    ).stdout


def _repo_valido(repo: str) -> str:
    if not _REPO.match(repo):
        raise RuntimeError(f"nome de repositório inválido no registro: {repo!r}")
    return repo


def maior_tag(saida: str) -> str | None:
    """Maior tag `vX.Y.Z` de uma saída de `git ls-remote --tags` (sem pré-lançamentos)."""
    tags = []
    for line in saida.splitlines():
        name = line.split("refs/tags/")[-1]
        if m := _TAG.match(name):
            tags.append((tuple(int(x) for x in m.groups()), name))
    return max(tags)[1] if tags else None


def ultima_tag(repo: str) -> str:
    """Maior tag `vX.Y.Z` do repositório (versões finais, sem pré-lançamento)."""
    repo = _repo_valido(repo)
    saida = _git("ls-remote", "--tags", "--refs", f"{ORG_URL}/{repo}.git", "v*", timeout=60)
    tag = maior_tag(saida)
    if tag is None:
        raise RuntimeError(f"{repo}: nenhuma tag vX.Y.Z")
    return tag


def _clona(repo: str, tag: str, destino: Path) -> None:
    """Clone raso e esparso (só `docs/`); aparece em `destino` inteiro ou não aparece.

    O clone vai para uma pasta temporária única ao lado de `destino`, de modo que dois
    clones do mesmo repositório (builds simultâneos, ou um resto de build interrompido)
    nunca escrevem no mesmo lugar.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = Path(tempfile.mkdtemp(dir=destino.parent, prefix=f"{destino.name}.parcial-"))
    try:
        _git(
            "clone", "--quiet", "--depth", "1", "--filter=blob:none", "--sparse",
            "--branch", tag, f"{ORG_URL}/{repo}.git", str(parcial),
            timeout=300,
        )  # fmt: skip
        _git("-C", str(parcial), "sparse-checkout", "set", "docs", timeout=300)
        try:
            parcial.rename(destino)
        except OSError:
            if not destino.is_dir():
                raise
            # Outro build publicou a mesma tag antes: vale o que já está lá.
    finally:
        shutil.rmtree(parcial, ignore_errors=True)


def _docs_do_fetcher(repo: str) -> tuple[Path, str] | None:
    """Pasta `docs/` do fetcher e a versão (tag) lida; None se não tem `docs/`."""
    repo = _repo_valido(repo)
    local = os.environ.get("DADOS_FETCHERS_LOCAL")
    if local:
        docs = Path(local) / repo / "docs"
        return (docs, "local") if docs.is_dir() else None
    tag = _lidos.get(repo) or ultima_tag(repo)  # uma consulta de tags por repositório e build
    _lidos[repo] = tag
    destino = CACHE / f"{repo}@{tag}"
    if not destino.is_dir():
        _clona(repo, tag, destino)
    return (destino / "docs", tag) if (destino / "docs").is_dir() else None


def poda_cache(manter: set[str], cache: Path | None = None) -> list[str]:
    """Apaga do cache o que não é da tag corrente (`<repo>@<tag>`); devolve os nomes."""
    cache = CACHE if cache is None else cache
    if not cache.is_dir():
        return []
    apagados = []
    for pasta in sorted(cache.iterdir()):
        if pasta.name not in manter:
            shutil.rmtree(pasta, ignore_errors=True)
            apagados.append(pasta.name)
    return apagados


def _separa(texto: str) -> tuple[dict, str]:
    m = re.match(r"---\n(.*?)\n---\n?", texto, re.S)
    if not m:
        return {}, texto
    return yaml.safe_load(m.group(1)) or {}, texto[m.end() :]


def _recorta(texto: str, limite: int = 160) -> str:
    texto = " ".join(texto.split())
    if len(texto) <= limite:
        return texto
    return texto[: limite - 1].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


_LINK_PARA_README = re.compile(r"\]\(((?:\.{1,2}/)*)README\.md(?=[#)])")


def _links_do_indice(texto: str) -> str:
    """No coletor, `docs/README.md` é o índice; no site ele vira `index.md`.

    Os links para o índice ficam escritos como `README.md` (é o que vale no repositório
    do coletor); aqui passam a apontar para a página que o site de fato tem.
    """
    return _LINK_PARA_README.sub(r"](\1index.md", texto)


def _com_front_matter(texto: str, titulo: str, descricao: str) -> str:
    """Acrescenta title/description ao cabeçalho da página (a norma usa `dataset:`)."""
    texto = _links_do_indice(texto)
    meta, corpo = _separa(texto)
    meta = {"title": titulo, "description": _recorta(descricao), **meta}
    cab = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=10_000)
    return f"---\n{cab}---\n\n{corpo.lstrip()}"


def _primeiro_paragrafo(corpo: str) -> str:
    for bloco in corpo.split("\n\n"):
        bloco = bloco.strip()
        if bloco and not bloco.startswith(("#", "|", "-", "!", "<")):
            return bloco
    return ""


def _arquivo_seguro(caminho: Path, raiz: Path) -> Path:
    """Aceita só arquivos (e pastas) do próprio clone: sem link simbólico e sem sair de `raiz`.

    O conteúdo do repositório do fetcher não é confiável para o build: um link
    simbólico em `docs/` poderia fazer o build ler, e publicar, um arquivo qualquer
    da máquina que o executa.
    """
    if caminho.is_symlink():
        raise RuntimeError(f"{caminho}: link simbólico não é aceito na documentação dos dados")
    if not caminho.resolve().is_relative_to(raiz.resolve()):
        raise RuntimeError(f"{caminho}: fora do repositório do fetcher ({raiz})")
    return caminho


def _importa(entrada: dict) -> Importado | None:
    repo = entrada["repo"]
    achado = _docs_do_fetcher(repo)
    if achado is None:
        log.info("%s: sem docs/ na última versão, nada a importar", repo)
        return None
    docs, tag = achado
    raiz = docs.parent  # o clone (ou a cópia local) do repositório do fetcher
    _arquivo_seguro(docs, raiz)
    if not _arquivo_seguro(docs / "README.md", raiz).is_file():
        # A norma exige docs/README.md; sem ele a documentação ainda não foi adotada.
        log.info("%s (%s): docs/ sem README.md, nada a importar", repo, tag)
        return None
    destino = entrada["destino"].strip("/")
    # O botão "editar" só funciona num ramo (numa tag o GitHub mostra o arquivo sem
    # editor), então o link aponta para o ramo principal mesmo quando o conteúdo
    # publicado é o de uma tag.
    base_edicao = f"{ORG_URL}/{repo}/blob/main/docs"
    arquivos: list[tuple[str, str | Path]] = []
    edicoes: dict[str, str] = {}
    nav_datasets: list = []

    readme = (docs / "README.md").read_text(encoding="utf-8")
    corpo = _separa(readme)[1]
    titulo_ini = f"Dados do {repo}"
    h1 = re.search(r"^# (.+)$", corpo, re.M)
    indice = f"{destino}/index.md"
    arquivos.append(
        (
            indice,
            _com_front_matter(
                readme,
                (h1.group(1).replace("`", "") if h1 else titulo_ini),
                _primeiro_paragrafo(corpo) or titulo_ini,
            ),
        )
    )
    edicoes[indice] = f"{base_edicao}/README.md"

    datasets = _arquivo_seguro(docs / "datasets", raiz)
    for pagina in sorted(datasets.glob("*.md")):
        texto = _arquivo_seguro(pagina, raiz).read_text(encoding="utf-8")
        ds = _separa(texto)[0].get("dataset") or {}
        titulo = ds.get("titulo") or pagina.stem
        src_uri = f"{destino}/datasets/{pagina.name}"
        arquivos.append((src_uri, _com_front_matter(texto, titulo, ds.get("resumo", titulo))))
        edicoes[src_uri] = f"{base_edicao}/datasets/{pagina.name}"
        nav_datasets.append({titulo: src_uri})
    for esquema in sorted(datasets.glob("*.schema.json")):
        arquivos.append((f"{destino}/datasets/{esquema.name}", _arquivo_seguro(esquema, raiz)))

    log.info("dados do %s importados da versão %s (%d arquivos)", repo, tag, len(arquivos))
    nav = [{"Visão geral": indice}, *nav_datasets]
    return Importado(entrada, tag, arquivos, nav, edicoes)


def _importa_ou_erro(entrada: dict) -> tuple[Importado | None, Exception | None]:
    """Roda `_importa` e devolve o erro em vez de levantá-lo (para o pool de threads)."""
    try:
        return _importa(entrada), None
    except Exception as exc:  # noqa: BLE001 - rede, git ou formato; o chamador decide
        return None, exc


def _importa_repositorio(entradas: list[dict]) -> list[tuple[Importado | None, Exception | None]]:
    """Importa, em sequência, as entradas que compartilham um mesmo repositório.

    Dois coletores do registro podem apontar para o mesmo repositório: o clone (e a
    consulta de tags) acontece uma só vez, e uma falha vale para todas as entradas.
    """
    resultados: list[tuple[Importado | None, Exception | None]] = []
    for entrada in entradas:
        resultado = _importa_ou_erro(entrada)
        resultados.append(resultado)
        if resultado[1] is not None:
            resultados += [resultado] * (len(entradas) - len(resultados))
            break
    return resultados


def _insere_na_nav(itens: list, pagina: str, nav_dados: list) -> bool:
    """Troca a folha `pagina` por uma seção: a página do coletor + "Dados"."""
    for item in itens:
        if isinstance(item, dict):
            for titulo, valor in item.items():
                if valor == pagina:
                    item[titulo] = [pagina, {"Dados": nav_dados}]
                    return True
                if isinstance(valor, list) and _insere_na_nav(valor, pagina, nav_dados):
                    return True
    return False


def _entradas(config) -> list[dict]:
    """Um coletor por entrada do registro que tem página no site."""
    fetchers = config["extra"].get("registro_fetchers")
    if not fetchers:
        raise RuntimeError(
            "registro dos coletores não carregado: hooks/registro.py deve vir "
            "antes de dados_fetchers.py em `hooks`"
        )
    entradas = []
    for f in fetchers:
        pasta, dist = f["docs_pasta"], f["distribution"]
        entradas.append(
            {
                "repo": f["repo"].rstrip("/").rsplit("/", 1)[-1],
                "pagina": f"fontes/{pasta}/{dist}.md",
                "destino": f"fontes/{pasta}/{dist}/dados",
            }
        )
    return entradas


def on_config(config):
    _importados.clear()
    _edicoes.clear()
    _lidos.clear()
    entradas = _entradas(config)
    por_repo: dict[str, list[dict]] = {}
    for entrada in entradas:
        por_repo.setdefault(entrada["repo"], []).append(entrada)
    with ThreadPoolExecutor(max_workers=PARALELISMO) as pool:
        lotes = list(pool.map(_importa_repositorio, por_repo.values()))
    resultados = {
        entrada["pagina"]: resultado
        for grupo, lote in zip(por_repo.values(), lotes, strict=True)
        for entrada, resultado in zip(grupo, lote, strict=True)
    }

    falhas = 0
    for entrada in entradas:
        importado, erro = resultados[entrada["pagina"]]
        if erro is not None:
            if _strict():
                raise erro
            falhas += 1
            log.warning("dados do %s não importados: %s", entrada["repo"], erro)
            continue
        if importado is None:
            continue
        if not _insere_na_nav(config["nav"], entrada["pagina"], importado.nav):
            raise RuntimeError(
                f"{entrada['repo']}: página {entrada['pagina']} não está na navegação"
            )
        _importados.append(importado)
        _edicoes.update(importado.edicoes)

    if not os.environ.get("DADOS_FETCHERS_LOCAL") and not falhas:
        manter = {f"{repo}@{tag}" for repo, tag in _lidos.items()}
        for nome in poda_cache(manter):
            log.info("cache de dados: %s removido (tag antiga)", nome)
    return config


def on_files(files, config):
    for importado in _importados:
        for src_uri, conteudo in importado.arquivos:
            if isinstance(conteudo, Path):
                arq = File.generated(config, src_uri, abs_src_path=str(conteudo))
            else:
                arq = File.generated(config, src_uri, content=conteudo)
            files.append(arq)
    return files


def on_page_context(context, page, config, nav):
    """Páginas importadas: edição no repositório do fetcher e sem data de revisão do build."""
    url = _edicoes.get(page.file.src_uri)
    if url is None:
        return context
    page.edit_url = url
    for chave in [k for k in page.meta if k.startswith(_DATAS_GIT)]:
        del page.meta[chave]
    return context
