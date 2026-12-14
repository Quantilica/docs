"""Valida front-matter e o modelo das páginas de fonte.

Regras:
- toda página em docs/ (exceto assets/) tem front-matter YAML válido, com `title` e `description`;
- `description` entre 50 e 160 caracteres;
- exatamente um H1 fora de blocos de código;
- páginas de coletor (fontes/*/*-fetcher.md) têm as seções "Instalação" e "Saiba mais";
- páginas × registro público, nos dois sentidos: todo coletor com `docs_pasta` tem
  a página fontes/<pasta>/<distribuição>.md, e toda página de coletor é de um
  coletor do registro, na pasta certa;
- os blocos gerados do registro (marcadores `registro:inicio`) estão em dia.

O registro vem do índice público (ou de `REGISTRO_LOCAL`); sem ele a checagem falha.

Com `--importadas`, confere também as páginas que o build importa dos repositórios dos
fetchers (hooks/dados_fetchers.py; mesmas tags, mesmo cache, `DADOS_FETCHERS_LOCAL` vale):
título, descrição e um único H1. Aqui os problemas são só avisos (a correção é no
repositório do fetcher e não deve travar a publicação do site).

Roda de qualquer diretório. Uso:
    uv run python tools/check_pages.py [--importadas]
"""

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

import yaml
from _registro import carrega_hook

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REQUIRED_SECTIONS = ("instalação", "saiba mais")


def _split(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, text
    fm: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "-")):
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip("\"'")
    return fm, text[m.end() :]


def _yaml_invalido(text: str) -> str | None:
    """Mensagem de erro se o front-matter não é YAML válido (o MkDocs descarta o bloco todo)."""
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return None
    try:
        yaml.safe_load(m.group(1))
    except yaml.YAMLError as exc:
        return str(exc).splitlines()[0]
    return None


def _headings(body: str) -> list[tuple[int, str]]:
    out, fence = [], False
    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and (m := re.match(r"^(#{1,6})\s+(.*?)\s*#*$", line)):
            out.append((len(m.group(1)), m.group(2).strip("` ")))
    return out


def confere_registro(erros: list[str], docs: Path = DOCS, hook: ModuleType | None = None) -> None:
    hook = hook or carrega_hook()
    fetchers = hook.carregar_registro()
    grupos = hook.organiza(fetchers, hook.carregar_grupos_do_yml())
    esperadas = {hook._pagina(f) for f in fetchers if f.get("docs_pasta")}
    existentes = {p.relative_to(docs).as_posix() for p in docs.glob("fontes/*/*-fetcher.md")}
    for rel in sorted(esperadas - existentes):
        erros.append(f"{rel}: coletor do registro sem página")
    for rel in sorted(existentes - esperadas):
        erros.append(f"{rel}: página de coletor que o registro não tem (ou em outra pasta)")
    for rel in hook.blocos_desatualizados(grupos):
        erros.append(
            f"{rel}: bloco gerado desatualizado (uv run python hooks/registro.py --escrever)"
        )


def confere_pagina(rel: str, texto: str, *, completa: bool = True) -> list[str]:
    """Problemas de uma página (`rel` relativo a docs/; `texto` com front-matter).

    `completa=False` (páginas importadas): sem o piso de 50 caracteres da descrição e
    sem as seções do modelo de coletor, que só valem para os manuais deste repositório.
    """
    erros: list[str] = []
    fm, body = _split(texto)
    if (invalido := _yaml_invalido(texto)) is not None:
        erros.append(
            f"{rel}: front-matter não é YAML válido ({invalido}); ponha o valor entre aspas"
        )
    for key in ("title", "description"):
        if not fm.get(key):
            erros.append(f"{rel}: falta `{key}` no front-matter")
    n = len(fm.get("description", ""))
    piso = 50 if completa else 1
    if fm.get("description") and not piso <= n <= 160:
        erros.append(f"{rel}: description com {n} caracteres (esperado {piso} a 160)")
    heads = _headings(body)
    h1 = [t for lvl, t in heads if lvl == 1]
    if len(h1) != 1:
        erros.append(f"{rel}: {len(h1)} H1 (esperado 1)")
    if completa and re.fullmatch(r"fontes/[^/]+/[^/]+-fetcher\.md", rel):
        h2 = {t.lower() for lvl, t in heads if lvl == 2}
        for sec in REQUIRED_SECTIONS:
            if sec not in h2:
                erros.append(f'{rel}: falta a seção H2 "{sec}"')
    return erros


def confere_manuais(docs: Path = DOCS) -> tuple[int, list[str]]:
    erros: list[str] = []
    paginas = sorted(docs.rglob("*.md"))
    for page in paginas:
        rel = page.relative_to(docs).as_posix()
        erros += confere_pagina(rel, page.read_text(encoding="utf-8"))
    return len(paginas), erros


def _carrega_dados_fetchers() -> ModuleType:
    caminho = ROOT / "hooks" / "dados_fetchers.py"
    spec = importlib.util.spec_from_file_location("dados_fetchers_hook", caminho)
    if spec is None or spec.loader is None:
        raise ImportError(f"não foi possível carregar {caminho}")
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["dados_fetchers_hook"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def confere_importadas() -> tuple[int, list[str]]:
    """Avisos sobre as páginas importadas dos fetchers (as mesmas que o build publica)."""
    registro = carrega_hook()
    dados = _carrega_dados_fetchers()
    config = {
        "extra": {"registro_fetchers": [f for f in registro.carregar_registro() if f["docs_pasta"]]}
    }
    avisos: list[str] = []
    n = 0
    for entrada in dados._entradas(config):
        try:
            importado = dados._importa(entrada)
        except Exception as exc:  # noqa: BLE001 - rede ou git: o build é quem decide falhar
            avisos.append(f"{entrada['repo']}: não foi possível ler os dados ({exc})")
            continue
        if importado is None:
            continue
        for src_uri, conteudo in importado.arquivos:
            if isinstance(conteudo, str):
                n += 1
                avisos += confere_pagina(src_uri, conteudo, completa=False)
    return n, avisos


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    erros: list[str] = []
    confere_registro(erros)
    n, achados = confere_manuais()
    erros += achados
    for e in erros:
        print(e)
    print(f"{n} página(s) conferida(s), {len(erros)} problema(s)")
    if "--importadas" in argv:
        n_imp, avisos = confere_importadas()
        for a in avisos:
            print(f"aviso: {a}")
        print(f"{n_imp} página(s) importada(s) conferida(s), {len(avisos)} aviso(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
