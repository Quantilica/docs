"""Confere os arquivos essenciais do site construído.

Falha se faltar (ou estiver vazio) algum de `llms.txt`, `sitemap.xml`, `robots.txt` e
`404.html`; se a `404.html` não for a do modelo `overrides/404.html` (o GitHub Pages a
serve em qualquer endereço inexistente); ou se a 404 aparecer no sitemap.

Roda de qualquer diretório. Uso:
    uv run properdocs build --strict && uv run python tools/check_site.py site
"""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

ESSENCIAIS = ("llms.txt", "sitemap.xml", "robots.txt", "404.html")
MARCA_404 = "Página não encontrada"
NS_SITEMAP = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def urls_do_sitemap(texto: str) -> list[str]:
    raiz = ElementTree.fromstring(texto)  # noqa: S314 - arquivo gerado pelo próprio build
    return [(loc.text or "").strip() for loc in raiz.iter(f"{NS_SITEMAP}loc")]


def e_pagina_404(url: str) -> bool:
    """A URL é a da página 404 (`/404/` ou `/404.html`), não só contém "404" no caminho."""
    ultimo = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
    return ultimo in ("404", "404.html")


def confere_site(site: Path) -> list[str]:
    erros: list[str] = []
    for nome in ESSENCIAIS:
        arquivo = site / nome
        if not arquivo.is_file() or arquivo.stat().st_size == 0:
            erros.append(f"{nome}: ausente ou vazio em {site}")
    if erros:
        return erros

    if MARCA_404 not in (site / "404.html").read_text(encoding="utf-8"):
        erros.append("404.html: não é a página do modelo overrides/404.html")
    urls = urls_do_sitemap((site / "sitemap.xml").read_text(encoding="utf-8"))
    if not urls:
        erros.append("sitemap.xml: sem nenhuma URL")
    erros += [
        f"sitemap.xml: a 404 não deve estar no sitemap ({u})" for u in urls if e_pagina_404(u)
    ]
    if not (site / "llms.txt").read_text(encoding="utf-8").startswith("# "):
        erros.append("llms.txt: deveria começar com o título (`# `)")
    if "sitemap:" not in (site / "robots.txt").read_text(encoding="utf-8").lower():
        erros.append("robots.txt: sem a linha `Sitemap:`")
    return erros


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    site = Path(argv[0] if argv else "site")
    erros = confere_site(site)
    for e in erros:
        print(e)
    print(f"{site}: {len(ESSENCIAIS)} arquivo(s) essencial(is) conferido(s), {len(erros)} erro(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
