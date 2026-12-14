"""tools/check_pages.py: regras de front-matter e do modelo das páginas, sem rede."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

DESC = "d" * 60

OK = f"---\ntitle: Página\ndescription: {DESC}\n---\n\n# Página\n\ntexto\n"


def test_split_le_o_front_matter_simples(check_pages):
    fm, corpo = check_pages._split('---\ntitle: "A: b"\ndescription: x\nlista:\n  - 1\n---\n# H\n')
    assert fm == {"title": "A: b", "description": "x", "lista": ""}
    assert corpo == "# H\n"


def test_split_sem_front_matter(check_pages):
    assert check_pages._split("# H\n") == ({}, "# H\n")


def test_headings_ignora_codigo_cercado(check_pages):
    corpo = "# Um\n```bash\n# comentário\n```\n~~~\n## falso\n~~~\n## Dois ##\n### `Três`\n"
    assert check_pages._headings(corpo) == [(1, "Um"), (2, "Dois"), (3, "Três")]


def test_confere_pagina_ok(check_pages):
    assert check_pages.confere_pagina("a.md", OK) == []


def test_confere_pagina_aponta_front_matter_ausente(check_pages):
    erros = check_pages.confere_pagina("a.md", "# Só H1\n")
    assert "a.md: falta `title` no front-matter" in erros
    assert "a.md: falta `description` no front-matter" in erros


def test_confere_pagina_limites_da_descricao(check_pages):
    curta = OK.replace(DESC, "curta")
    longa = OK.replace(DESC, "x" * 161)
    assert "a.md: description com 5 caracteres (esperado 50 a 160)" in check_pages.confere_pagina(
        "a.md", curta
    )
    assert "a.md: description com 161 caracteres (esperado 50 a 160)" in check_pages.confere_pagina(
        "a.md", longa
    )
    # importadas: sem piso de 50, mas o teto de 160 vale
    assert check_pages.confere_pagina("a.md", curta, completa=False) == []
    assert check_pages.confere_pagina("a.md", longa, completa=False) != []


def test_confere_pagina_exige_um_unico_h1(check_pages):
    sem = OK.replace("# Página\n", "")
    dois = OK + "\n# Outro\n"
    assert "a.md: 0 H1 (esperado 1)" in check_pages.confere_pagina("a.md", sem)
    assert "a.md: 2 H1 (esperado 1)" in check_pages.confere_pagina("a.md", dois)


def test_confere_pagina_de_coletor_exige_secoes(check_pages):
    rel = "fontes/ibge/x-fetcher.md"
    assert set(check_pages.confere_pagina(rel, OK)) == {
        f'{rel}: falta a seção H2 "instalação"',
        f'{rel}: falta a seção H2 "saiba mais"',
    }
    completo = OK + "\n## Instalação\n\n## Saiba mais\n"
    assert check_pages.confere_pagina(rel, completo) == []
    assert check_pages.confere_pagina(rel, OK, completa=False) == []


def test_confere_manuais_percorre_a_pasta(check_pages, tmp_path):
    (tmp_path / "ok.md").write_text(OK, encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "ruim.md").write_text("# H\n", encoding="utf-8")
    n, erros = check_pages.confere_manuais(tmp_path)
    assert n == 2
    assert all(e.startswith("sub/ruim.md") for e in erros)
    assert len(erros) == 2


def hook_falso(fetchers, bloqueados=()):
    return SimpleNamespace(
        carregar_registro=lambda: fetchers,
        carregar_grupos_do_yml=lambda: [],
        organiza=lambda f, g: [],
        _pagina=lambda f: f"fontes/{f['docs_pasta']}/{f['distribution']}.md",
        blocos_desatualizados=lambda grupos: list(bloqueados),
    )


def test_confere_registro_nos_dois_sentidos(check_pages, tmp_path):
    (tmp_path / "fontes" / "ibge").mkdir(parents=True)
    (tmp_path / "fontes" / "ibge" / "sidra-fetcher.md").write_text(OK, encoding="utf-8")
    (tmp_path / "fontes" / "ibge" / "orfa-fetcher.md").write_text(OK, encoding="utf-8")
    fetchers = [
        {"docs_pasta": "ibge", "distribution": "sidra-fetcher"},
        {"docs_pasta": "ibge", "distribution": "faltando-fetcher"},
        {"docs_pasta": None, "distribution": "sem-pagina-fetcher"},
    ]
    erros: list[str] = []
    check_pages.confere_registro(
        erros, docs=tmp_path, hook=hook_falso(fetchers, ["fontes/index.md"])
    )
    assert erros == [
        "fontes/ibge/faltando-fetcher.md: coletor do registro sem página",
        "fontes/ibge/orfa-fetcher.md: página de coletor que o registro não tem (ou em outra pasta)",
        "fontes/index.md: bloco gerado desatualizado (uv run python hooks/registro.py --escrever)",
    ]


def test_main_devolve_o_codigo_de_saida(check_pages, tmp_path, monkeypatch, capsys):
    (tmp_path / "a.md").write_text(OK, encoding="utf-8")
    monkeypatch.setattr(check_pages, "DOCS", tmp_path)
    monkeypatch.setattr(check_pages, "confere_registro", lambda erros: None)
    monkeypatch.setattr(check_pages, "confere_manuais", lambda: (1, []))
    assert check_pages.main([]) == 0
    assert "1 página(s) conferida(s), 0 problema(s)" in capsys.readouterr().out
    monkeypatch.setattr(
        check_pages, "confere_manuais", lambda: (1, ["a.md: falta `title` no front-matter"])
    )
    assert check_pages.main([]) == 1
    assert "a.md: falta `title`" in capsys.readouterr().out


def test_main_com_importadas_so_avisa(check_pages, monkeypatch, capsys):
    monkeypatch.setattr(check_pages, "confere_registro", lambda erros: None)
    monkeypatch.setattr(check_pages, "confere_manuais", lambda: (1, []))
    monkeypatch.setattr(
        check_pages, "confere_importadas", lambda: (2, ["x/index.md: 0 H1 (esperado 1)"])
    )
    assert check_pages.main(["--importadas"]) == 0
    saida = capsys.readouterr().out
    assert "aviso: x/index.md: 0 H1 (esperado 1)" in saida
    assert "2 página(s) importada(s) conferida(s), 1 aviso(s)" in saida


def test_roda_a_partir_de_qualquer_diretorio(check_pages):
    raiz = Path(check_pages.__file__).resolve().parents[1]
    assert check_pages.DOCS == raiz / "docs"
    assert check_pages.DOCS.is_absolute()


def test_front_matter_yaml_invalido_e_erro(check_pages):
    # `description:` sem aspas com ": " dentro quebra o YAML e o MkDocs perde título e descrição.
    texto = f"---\ntitle: Página\ndescription: Camada SQL: carrega {DESC}\n---\n\n# Página\n"
    erros = check_pages.confere_pagina("a.md", texto)
    assert any("não é YAML válido" in e for e in erros)


def test_front_matter_yaml_com_aspas_e_valido(check_pages):
    texto = f'---\ntitle: Página\ndescription: "Camada SQL: carrega {DESC}"\n---\n\n# Página\n'
    assert check_pages.confere_pagina("a.md", texto) == []
