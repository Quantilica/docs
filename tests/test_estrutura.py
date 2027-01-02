"""Invariantes do repositório que já quebraram uma vez."""

from __future__ import annotations

import io
import re
from pathlib import Path

import pytest
import yaml
from conftest import _carrega
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class _Loader(yaml.SafeLoader):
    """Lê o properdocs.yml sem resolver as tags `!ENV` e `!!python`."""


_Loader.add_multi_constructor("", lambda loader, suffix, node: None)


def _yml() -> dict:
    return yaml.load((ROOT / "properdocs.yml").read_text(encoding="utf-8"), Loader=_Loader)  # noqa: S506


def test_a_404_e_um_modelo_do_tema_e_nao_uma_pagina():
    # `docs/404.md` viraria `/404/index.html` (o Pages serve `/404.html`) e entraria no sitemap.
    assert (ROOT / "overrides" / "404.html").is_file()
    assert not (ROOT / "docs" / "404.md").exists()


def test_paginas_fora_da_navegacao_sao_avisadas():
    assert _yml()["validation"]["omitted_files"] == "warn"


def test_o_site_nao_carrega_fontes_nem_scripts_de_terceiros_em_todas_as_paginas():
    config = _yml()
    assert "extra_javascript" not in config
    for css in config["extra_css"]:
        assert not css.startswith("http")
    assert config["theme"]["font"] is False
    main = (ROOT / "overrides" / "main.html").read_text(encoding="utf-8")
    assert "fonts.bunny.net" not in main
    assert "fonts.googleapis.com" not in main


def test_o_rodape_nao_embute_o_desenho_da_gata():
    rodape = (ROOT / "overrides" / "partials" / "footer.html").read_text(encoding="utf-8")
    assert "gata-linha" not in rodape
    css = (ROOT / "docs" / "styles" / "qds-material.css").read_text(encoding="utf-8")
    assert 'url("../assets/gata/gata-linha.svg")' in css


def test_os_logos_reduzidos_estao_em_dia():
    gerador = _carrega("tool_gera_logo", ROOT / "tools" / "gera_logo_header.py")
    assert gerador.main(["--check"]) == 0


def test_a_conferencia_do_logo_ve_a_imagem_e_nao_os_bytes():
    gerador = _carrega("tool_gera_logo", ROOT / "tools" / "gera_logo_header.py")
    novo = gerador.gera()
    with Image.open(io.BytesIO(novo)) as img:
        outro = io.BytesIO()
        img.save(outro, format="PNG", compress_level=1)
        virada = io.BytesIO()
        img.convert("RGBA").transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(virada, format="PNG")
    assert outro.getvalue() != novo
    assert gerador.equivale(outro.getvalue(), novo)
    assert not gerador.equivale(virada.getvalue(), novo)
    assert not gerador.equivale(gerador.gera(lado=48), novo)


def _separador_da_busca() -> re.Pattern[str]:
    for plugin in _yml()["plugins"]:
        if isinstance(plugin, dict) and "search" in plugin:
            return re.compile(plugin["search"]["separator"])
    raise AssertionError("plugin search sem separator")


@pytest.mark.parametrize(
    ("texto", "termos"),
    [
        # Partes de palavras compostas acham o conjunto (`sidra` -> `ibge-sidra-fetcher`).
        ("ibge-sidra-fetcher", ["ibge", "sidra", "fetcher"]),
        ("sih-rd", ["sih", "rd"]),
        ("a,b:c (d)", ["a", "b", "c", "d"]),
        ("pasta/arquivo.csv", ["pasta", "arquivo", "csv"]),
        # O sublinhado e o ponto entre dígitos ficam dentro do termo.
        ("valores_regional", ["valores_regional"]),
        ("v1.2.3", ["v1.2.3"]),
    ],
)
def test_busca_separa_palavras_compostas_pelo_hifen(texto, termos):
    assert [t for t in _separador_da_busca().split(texto) if t] == termos


def _main_html() -> str:
    return (ROOT / "overrides" / "main.html").read_text(encoding="utf-8")


def test_mathjax_e_decidido_no_navegador_e_nao_so_pelo_html_inicial():
    # Com `navigation.instant` o Material só reexecuta os scripts de dentro do container:
    # um `{% if 'arithmatex' in page.content %}` deixaria a página de fórmulas, aberta por
    # navegação instantânea, com o `\[...\]` cru.
    main = _main_html()
    assert "document$.subscribe" in main
    assert 'querySelector(".arithmatex")' in main
    assert "page.content" not in main
    assert "typesetPromise" in main


def test_mathjax_vem_de_versao_fixa_com_sri_e_so_e_injetado_sob_demanda():
    main = _main_html()
    assert "mathjax@3.2.2/es5/tex-chtml.js" in main
    assert re.search(r'SRI_MATHJAX = "sha384-[A-Za-z0-9+/]{64}"', main)
    assert "script.integrity = SRI_MATHJAX" in main
    assert 'script.crossOrigin = "anonymous"' in main
    # Nenhum <script src> de terceiros no modelo: sem fórmula na página, sem requisição.
    assert not re.search(r"<script[^>]+src=", main)
    # A configuração (delimitadores do arithmatex) vem antes da injeção do script.
    assert main.index("window.MathJax = {") < main.index("document.head.appendChild(script)")
    assert r'inlineMath: [["\\(", "\\)"]]' in main
    assert r'displayMath: [["\\[", "\\]"]]' in main


def test_as_fontes_do_css_existem():
    css = (ROOT / "docs" / "styles" / "fonts.css").read_text(encoding="utf-8")
    arquivos = [
        linha.split('url("../assets/fonts/')[1].split('"')[0]
        for linha in css.splitlines()
        if "url(" in linha
    ]
    assert arquivos
    for nome in arquivos:
        assert (ROOT / "docs" / "assets" / "fonts" / nome).is_file(), nome


def _publish() -> dict:
    texto = (ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8")
    return yaml.safe_load(texto)


@pytest.mark.parametrize("job", ["alerta-falha", "alerta-resolvido"])
def test_alerta_so_enxerga_a_issue_que_o_proprio_workflow_abriu(job):
    # Qualquer pessoa pode abrir uma issue com o mesmo título: sem filtrar por autor, rótulo
    # e título exato, ela silenciaria o alerta (ou seria fechada por ele).
    passo = _publish()["jobs"][job]["steps"][0]
    assert passo["env"]["AUTOR"] == "github-actions[bot]"
    assert passo["env"]["ROTULO"] == "publicacao-falhou"
    script = passo["run"]
    assert "labels=$ROTULO" in script
    assert ".user.login == env.AUTOR" in script
    assert ".title == env.TITULO" in script
    assert "--search" not in script  # a busca por texto aceita títulos parecidos


def test_alerta_cria_o_rotulo_e_abre_a_issue_com_ele():
    script = _publish()["jobs"]["alerta-falha"]["steps"][0]["run"]
    assert 'gh label create "$ROTULO"' in script
    assert '--label "$ROTULO"' in script


@pytest.mark.parametrize("job", ["alerta-falha", "alerta-resolvido"])
def test_alerta_tem_so_a_permissao_de_issues(job):
    assert _publish()["jobs"][job]["permissions"] == {"issues": "write"}


def test_robots_do_front_matter_vira_meta_no_cabecalho():
    # O Material não lê `page.meta.robots`: sem isto o `noindex` das páginas arquivadas é inócuo.
    html = (ROOT / "overrides" / "main.html").read_text(encoding="utf-8")
    assert "page.meta.robots" in html
    assert 'name="robots"' in html


def test_paginas_arquivadas_pedem_noindex():
    arquivadas = [
        "fontes/ibge/sidra-sql.md",
        "fontes/ibge/sidra-pipelines.md",
        "fontes/bcb/bcb-sgs-sql.md",
        "fontes/bcb/bcb-sgs-pipelines.md",
    ]
    for rel in arquivadas:
        texto = (ROOT / "docs" / rel).read_text(encoding="utf-8")
        assert texto.startswith("---"), rel
        assert "robots: noindex" in texto.split("---")[1], rel
