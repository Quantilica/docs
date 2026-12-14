"""hooks/llms_txt.py: índice /llms.txt a partir da navegação."""

from __future__ import annotations

from types import SimpleNamespace


def pagina(url, title="T"):
    return SimpleNamespace(is_page=True, is_section=False, url=url, title=title)


def secao(title, *filhos):
    return SimpleNamespace(is_page=False, is_section=True, title=title, children=list(filhos))


def test_walk_marca_cada_pagina_com_a_secao_de_topo(llms_txt):
    saida = []
    itens = [
        pagina(""),
        secao("Guias", pagina("guias/"), secao("Receitas", pagina("guias/receitas/a/"))),
    ]
    llms_txt._walk(itens, "", saida)
    assert saida == [("", ""), ("Guias", "guias/"), ("Guias", "guias/receitas/a/")]


def test_on_nav_zera_o_estado_anterior(llms_txt):
    llms_txt._order.append(("velha", "x/"))
    llms_txt._meta["x/"] = ("a", "b")
    nav = SimpleNamespace(items=[pagina("novo/")])
    llms_txt.on_nav(nav, {}, None)
    assert llms_txt._order == [("", "novo/")]
    assert llms_txt._meta == {}


def test_on_page_markdown_guarda_titulo_e_descricao(llms_txt):
    llms_txt._meta.clear()
    page = SimpleNamespace(
        url="a/", title="Título da nav", meta={"title": "Do front-matter", "description": "Resumo"}
    )
    assert llms_txt.on_page_markdown("texto", page, {}, None) == "texto"
    assert llms_txt._meta["a/"] == ("Do front-matter", "Resumo")


def test_on_page_markdown_usa_o_titulo_da_pagina_sem_front_matter(llms_txt):
    llms_txt._meta.clear()
    page = SimpleNamespace(url="b/", title="Só título", meta={})
    llms_txt.on_page_markdown("", page, {}, None)
    assert llms_txt._meta["b/"] == ("Só título", "")


def test_on_post_build_escreve_o_llms_txt(llms_txt, tmp_path):
    llms_txt._order[:] = [
        ("", ""),
        ("Guias", "guias/"),
        ("Guias", "guias/b/"),
        ("Fontes", "fontes/"),
    ]
    llms_txt._meta.clear()
    llms_txt._meta.update(
        {
            "": ("Início", "A porta de entrada"),
            "guias/": ("Guias", "Como começar"),
            "guias/b/": ("Receita B", ""),
        }
    )
    config = {
        "site_url": "https://docs.exemplo.test/",
        "site_name": "Site de Teste",
        "site_description": "Descrição do site",
        "site_dir": str(tmp_path),
    }
    llms_txt.on_post_build(config)
    linhas = (tmp_path / "llms.txt").read_text(encoding="utf-8").splitlines()
    assert linhas[0] == "# Site de Teste"
    assert linhas[2] == "> Descrição do site"
    assert "## Início" in linhas
    assert "- [Início](https://docs.exemplo.test/): A porta de entrada" in linhas
    assert "## Guias" in linhas
    assert "- [Guias](https://docs.exemplo.test/guias/): Como começar" in linhas
    assert "- [Receita B](https://docs.exemplo.test/guias/b/)" in linhas
    assert linhas.index("## Guias") < linhas.index("## Fontes")
    # url sem metadados cai no próprio endereço, sem descrição
    assert "- [fontes/](https://docs.exemplo.test/fontes/)" in linhas
