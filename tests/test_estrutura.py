"""Invariantes do repositório que já quebraram uma vez."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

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
