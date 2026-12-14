"""tools/check_site.py: arquivos essenciais do site construído."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
SITEMAP = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    "<url><loc>https://docs.exemplo.test/</loc></url>{extra}</urlset>"
)


@pytest.fixture(scope="module")
def check_site():
    spec = importlib.util.spec_from_file_location("tool_check_site", TOOLS / "check_site.py")
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["tool_check_site"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture
def site(tmp_path):
    (tmp_path / "llms.txt").write_text("# Site\n", encoding="utf-8")
    (tmp_path / "sitemap.xml").write_text(SITEMAP.format(extra=""), encoding="utf-8")
    (tmp_path / "robots.txt").write_text("User-agent: *\nSitemap: https://x.test/sitemap.xml\n")
    (tmp_path / "404.html").write_text("<h1>Página não encontrada</h1>", encoding="utf-8")
    return tmp_path


def test_site_completo_passa(check_site, site):
    assert check_site.confere_site(site) == []
    assert check_site.main([str(site)]) == 0


@pytest.mark.parametrize("nome", ["llms.txt", "sitemap.xml", "robots.txt", "404.html"])
def test_arquivo_ausente_ou_vazio_falha(check_site, site, nome):
    (site / nome).unlink()
    assert check_site.confere_site(site) == [f"{nome}: ausente ou vazio em {site}"]
    (site / nome).write_text("", encoding="utf-8")
    assert check_site.confere_site(site) == [f"{nome}: ausente ou vazio em {site}"]


def test_404_do_tema_nao_basta(check_site, site):
    (site / "404.html").write_text("<h1>404 - Not found</h1>", encoding="utf-8")
    assert check_site.confere_site(site) == [
        "404.html: não é a página do modelo overrides/404.html"
    ]


def test_404_no_sitemap_falha(check_site, site):
    extra = "<url><loc>https://docs.exemplo.test/404/</loc></url>"
    (site / "sitemap.xml").write_text(SITEMAP.format(extra=extra), encoding="utf-8")
    assert check_site.confere_site(site) == [
        "sitemap.xml: a 404 não deve estar no sitemap (https://docs.exemplo.test/404/)"
    ]


@pytest.mark.parametrize(
    "url",
    [
        "https://docs.exemplo.test/404.html",
        "https://docs.exemplo.test/404",
        "https://docs.exemplo.test/404.html?x=1#topo",
    ],
)
def test_404_no_sitemap_em_outras_formas_tambem_falha(check_site, site, url):
    extra = f"<url><loc>{url}</loc></url>"
    (site / "sitemap.xml").write_text(SITEMAP.format(extra=extra), encoding="utf-8")
    assert check_site.confere_site(site) == [
        f"sitemap.xml: a 404 não deve estar no sitemap ({url})"
    ]


@pytest.mark.parametrize(
    "url",
    [
        "https://docs.exemplo.test/guias/404-erros/",
        "https://docs.exemplo.test/fontes/erro-404/",
        "https://docs.exemplo.test/404/pagina/",
        "https://docs.exemplo.test/dados/c404.html",
    ],
)
def test_url_que_so_contem_404_no_caminho_nao_e_a_404(check_site, site, url):
    extra = f"<url><loc>{url}</loc></url>"
    (site / "sitemap.xml").write_text(SITEMAP.format(extra=extra), encoding="utf-8")
    assert check_site.confere_site(site) == []


def test_robots_e_llms_malformados(check_site, site):
    (site / "robots.txt").write_text("User-agent: *\n", encoding="utf-8")
    (site / "llms.txt").write_text("sem título\n", encoding="utf-8")
    assert len(check_site.confere_site(site)) == 2
