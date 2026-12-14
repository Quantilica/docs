"""hooks/dados_fetchers.py: funções puras e a importação a partir de uma pasta local."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

# ---------------------------------------------------------------- _recorta


def test_recorta_mantem_texto_curto_e_junta_espacos(dados_fetchers):
    assert dados_fetchers._recorta("uma   frase\n curta") == "uma frase curta"


def test_recorta_corta_na_palavra_e_poe_reticencias(dados_fetchers):
    texto = "palavra " * 40
    saida = dados_fetchers._recorta(texto, limite=30)
    assert saida.endswith("…")
    assert len(saida) <= 30
    assert saida == "palavra palavra palavra…"


def test_recorta_tira_pontuacao_antes_das_reticencias(dados_fetchers):
    assert dados_fetchers._recorta("um dois, tres quatro", limite=12) == "um dois…"


def test_recorta_no_limite_exato_nao_corta(dados_fetchers):
    assert dados_fetchers._recorta("a" * 160) == "a" * 160


# ---------------------------------------------------------------- _links_do_indice


@pytest.mark.parametrize(
    ("entrada", "saida"),
    [
        ("[x](README.md)", "[x](index.md)"),
        ("[x](../README.md#secao)", "[x](../index.md#secao)"),
        ("[x](../../README.md)", "[x](../../index.md)"),
        ("[x](./README.md#a)", "[x](./index.md#a)"),
    ],
)
def test_links_do_indice_troca_readme_por_index(dados_fetchers, entrada, saida):
    assert dados_fetchers._links_do_indice(entrada) == saida


@pytest.mark.parametrize(
    "texto",
    ["[x](OUTRO_README.md)", "[x](README.mdx)", "[x](docs/README.md)", "README.md sem link"],
)
def test_links_do_indice_deixa_o_resto(dados_fetchers, texto):
    assert dados_fetchers._links_do_indice(texto) == texto


# ---------------------------------------------------------------- _com_front_matter


def test_com_front_matter_acrescenta_titulo_e_descricao(dados_fetchers):
    saida = dados_fetchers._com_front_matter("# Dados\n\ncorpo\n", "Título", "Descrição")
    assert saida == "---\ntitle: Título\ndescription: Descrição\n---\n\n# Dados\n\ncorpo\n"


def test_com_front_matter_preserva_o_cabecalho_existente(dados_fetchers):
    texto = "---\ndataset:\n  id: ipca\ntitle: Do arquivo\n---\n\nCorpo\n"
    saida = dados_fetchers._com_front_matter(texto, "Padrão", "Resumo")
    meta, corpo = dados_fetchers._separa(saida)
    assert meta["title"] == "Do arquivo"  # o que já está no arquivo vence o padrão
    assert meta["description"] == "Resumo"
    assert meta["dataset"] == {"id": "ipca"}
    assert corpo.lstrip() == "Corpo\n"


def test_com_front_matter_recorta_a_descricao_e_reescreve_links(dados_fetchers):
    saida = dados_fetchers._com_front_matter("[voltar](README.md)\n", "T", "palavra " * 50)
    meta, corpo = dados_fetchers._separa(saida)
    assert len(meta["description"]) <= 160
    assert meta["description"].endswith("…")
    assert "(index.md)" in corpo


# ---------------------------------------------------------------- tags


def test_maior_tag_compara_numericamente(dados_fetchers):
    saida = "\n".join(
        f"abc123\trefs/tags/{t}" for t in ["v0.9.0", "v0.10.0", "v0.2.11", "v0.10.0-rc1", "latest"]
    )
    assert dados_fetchers.maior_tag(saida) == "v0.10.0"


def test_maior_tag_sem_tags_validas(dados_fetchers):
    assert dados_fetchers.maior_tag("") is None
    assert dados_fetchers.maior_tag("abc\trefs/tags/v1.0\nabc\trefs/tags/1.0.0") is None


def test_ultima_tag_usa_o_git_e_valida_o_nome(dados_fetchers, monkeypatch):
    chamadas = []

    def falso(*args, timeout):
        chamadas.append(args)
        return "a\trefs/tags/v1.2.3\nb\trefs/tags/v1.10.0\n"

    monkeypatch.setattr(dados_fetchers, "_git", falso)
    assert dados_fetchers.ultima_tag("ibge-sidra-fetcher") == "v1.10.0"
    assert chamadas[0][0] == "ls-remote"
    with pytest.raises(RuntimeError, match="inválido"):
        dados_fetchers.ultima_tag("../outro")


# ---------------------------------------------------------------- clone e cache


def test_clona_raso_esparso_e_so_publica_o_clone_inteiro(dados_fetchers, tmp_path, monkeypatch):
    comandos = []

    def falso(*args, timeout):
        comandos.append(args)
        if args[0] == "clone":
            Path(args[-1]).mkdir(parents=True, exist_ok=True)
        return ""

    monkeypatch.setattr(dados_fetchers, "_git", falso)
    destino = tmp_path / "cache" / "x-fetcher@v1.0.0"
    dados_fetchers._clona("x-fetcher", "v1.0.0", destino)
    clone, esparso = comandos
    assert {"--depth", "--filter=blob:none", "--sparse"} <= set(clone)
    assert clone[clone.index("--branch") + 1] == "v1.0.0"
    assert clone[-2] == "https://github.com/Quantilica/x-fetcher.git"
    assert esparso[-2:] == ("set", "docs")
    assert destino.is_dir()
    assert [p.name for p in destino.parent.iterdir()] == [destino.name]  # nada de .parcial


def test_clone_interrompido_nao_vira_cache(dados_fetchers, tmp_path, monkeypatch):
    def falso(*args, timeout):
        if args[0] == "clone":
            Path(args[-1]).mkdir(parents=True, exist_ok=True)
            return ""
        raise RuntimeError("sparse-checkout falhou")

    monkeypatch.setattr(dados_fetchers, "_git", falso)
    destino = tmp_path / "x-fetcher@v1.0.0"
    with pytest.raises(RuntimeError, match="sparse-checkout"):
        dados_fetchers._clona("x-fetcher", "v1.0.0", destino)
    assert list(tmp_path.iterdir()) == []  # nem o destino nem a pasta temporária ficam


def test_clona_usa_pasta_temporaria_unica_e_ignora_resto_de_build_antigo(
    dados_fetchers, tmp_path, monkeypatch
):
    alvos = []

    def falso(*args, timeout):
        if args[0] == "clone":
            alvos.append(Path(args[-1]))
            (alvos[-1] / "docs").mkdir()
        return ""

    monkeypatch.setattr(dados_fetchers, "_git", falso)
    resto = tmp_path / "x-fetcher@v1.0.0.parcial"  # o nome fixo da versão anterior do hook
    resto.mkdir()
    (resto / "lixo").write_text("x", encoding="utf-8")
    dados_fetchers._clona("x-fetcher", "v1.0.0", tmp_path / "x-fetcher@v1.0.0")
    dados_fetchers._clona("x-fetcher", "v1.0.0", tmp_path / "x-fetcher@v1.0.1")
    assert len(set(alvos)) == 2
    assert resto not in alvos
    assert (resto / "lixo").is_file()  # o que não é nosso não é tocado
    assert (tmp_path / "x-fetcher@v1.0.0" / "docs").is_dir()
    assert all(a.name.startswith("x-fetcher@v1.0") and ".parcial-" in a.name for a in alvos)


def test_clona_aceita_que_outro_build_tenha_publicado_a_mesma_tag(
    dados_fetchers, tmp_path, monkeypatch
):
    destino = tmp_path / "x-fetcher@v1.0.0"

    def falso(*args, timeout):
        if args[0] == "clone":
            Path(args[-1]).mkdir(exist_ok=True)
            (Path(args[-1]) / "do-meu-clone").write_text("1", encoding="utf-8")
            # Enquanto clonávamos, outro build publicou a mesma tag.
            (destino / "docs").mkdir(parents=True)
        return ""

    monkeypatch.setattr(dados_fetchers, "_git", falso)
    dados_fetchers._clona("x-fetcher", "v1.0.0", destino)
    assert (destino / "docs").is_dir()
    assert not (destino / "do-meu-clone").exists()
    assert [p.name for p in tmp_path.iterdir()] == [destino.name]


def test_docs_do_fetcher_reaproveita_o_cache(dados_fetchers, tmp_path, monkeypatch):
    (tmp_path / "x-fetcher@v2.0.0" / "docs").mkdir(parents=True)
    monkeypatch.setattr(dados_fetchers, "CACHE", tmp_path)
    monkeypatch.setattr(dados_fetchers, "ultima_tag", lambda repo: "v2.0.0")

    def sem_clone(*args):
        raise AssertionError("não deveria clonar")

    monkeypatch.setattr(dados_fetchers, "_clona", sem_clone)
    dados_fetchers._lidos.clear()
    docs, tag = dados_fetchers._docs_do_fetcher("x-fetcher")
    assert tag == "v2.0.0"
    assert docs == tmp_path / "x-fetcher@v2.0.0" / "docs"
    assert dados_fetchers._lidos == {"x-fetcher": "v2.0.0"}


def test_docs_do_fetcher_recusa_nome_de_repositorio_estranho(dados_fetchers, tmp_path, monkeypatch):
    monkeypatch.setenv("DADOS_FETCHERS_LOCAL", str(tmp_path))
    with pytest.raises(RuntimeError, match="inválido"):
        dados_fetchers._docs_do_fetcher("../fora")


# ---------------------------------------------------------------- _insere_na_nav


def test_insere_na_nav_troca_a_folha_por_secao(dados_fetchers):
    nav = [{"Fontes": ["fontes/index.md", {"IBGE": ["a.md", {"sidra": "a/sidra.md"}]}]}]
    assert dados_fetchers._insere_na_nav(nav, "a/sidra.md", [{"Visão geral": "x.md"}])
    assert nav[0]["Fontes"][1]["IBGE"][1] == {
        "sidra": ["a/sidra.md", {"Dados": [{"Visão geral": "x.md"}]}]
    }


def test_insere_na_nav_devolve_falso_sem_a_pagina(dados_fetchers):
    nav = [{"A": ["a.md"]}]
    assert not dados_fetchers._insere_na_nav(nav, "b.md", [])
    assert nav == [{"A": ["a.md"]}]


# ---------------------------------------------------------------- poda do cache


def test_poda_cache_mantem_so_a_tag_corrente(dados_fetchers, tmp_path):
    for nome in ("a-fetcher@v1.0.0", "a-fetcher@v1.1.0", "b-fetcher@v2.0.0", "c@v1.parcial"):
        (tmp_path / nome).mkdir()
        (tmp_path / nome / "x").write_text("1", encoding="utf-8")
    apagados = dados_fetchers.poda_cache({"a-fetcher@v1.1.0", "b-fetcher@v2.0.0"}, cache=tmp_path)
    assert apagados == ["a-fetcher@v1.0.0", "c@v1.parcial"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a-fetcher@v1.1.0", "b-fetcher@v2.0.0"]


def test_poda_cache_sem_pasta(dados_fetchers, tmp_path):
    assert dados_fetchers.poda_cache(set(), cache=tmp_path / "nao-existe") == []


# ---------------------------------------------------------------- importação local


@pytest.fixture
def repo_local(tmp_path, monkeypatch):
    """Um repositório de fetcher com `docs/` (README, dois datasets e um esquema)."""
    docs = tmp_path / "x-fetcher" / "docs"
    (docs / "datasets").mkdir(parents=True)
    (docs / "README.md").write_text(
        "# Dados do `x`\n\nO coletor baixa a série X.\n\nVeja o [índice](README.md).\n",
        encoding="utf-8",
    )
    (docs / "datasets" / "serie.md").write_text(
        "---\ndataset:\n  titulo: Série X\n  resumo: A série mensal.\n---\n\n# Série X\n",
        encoding="utf-8",
    )
    (docs / "datasets" / "sem-meta.md").write_text("# Sem meta\n", encoding="utf-8")
    (docs / "datasets" / "serie.schema.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("DADOS_FETCHERS_LOCAL", str(tmp_path))
    return tmp_path


ENTRADA = {
    "repo": "x-fetcher",
    "pagina": "fontes/p/x-fetcher.md",
    "destino": "fontes/p/x-fetcher/dados",
}


def test_importa_gera_paginas_nav_e_links_de_edicao(dados_fetchers, repo_local):
    imp = dados_fetchers._importa(ENTRADA)
    assert imp is not None
    assert imp.tag == "local"
    uris = [u for u, _ in imp.arquivos]
    assert uris == [
        "fontes/p/x-fetcher/dados/index.md",
        "fontes/p/x-fetcher/dados/datasets/sem-meta.md",
        "fontes/p/x-fetcher/dados/datasets/serie.md",
        "fontes/p/x-fetcher/dados/datasets/serie.schema.json",
    ]
    indice = dict(imp.arquivos)["fontes/p/x-fetcher/dados/index.md"]
    meta, corpo = dados_fetchers._separa(indice)
    assert meta == {"title": "Dados do x", "description": "O coletor baixa a série X."}
    assert "(index.md)" in corpo
    serie_meta, _ = dados_fetchers._separa(
        dict(imp.arquivos)["fontes/p/x-fetcher/dados/datasets/serie.md"]
    )
    assert serie_meta["title"] == "Série X"
    assert serie_meta["description"] == "A série mensal."
    assert imp.nav == [
        {"Visão geral": "fontes/p/x-fetcher/dados/index.md"},
        {"sem-meta": "fontes/p/x-fetcher/dados/datasets/sem-meta.md"},
        {"Série X": "fontes/p/x-fetcher/dados/datasets/serie.md"},
    ]
    base = "https://github.com/Quantilica/x-fetcher/blob/main/docs"
    assert imp.edicoes["fontes/p/x-fetcher/dados/index.md"] == f"{base}/README.md"
    assert imp.edicoes["fontes/p/x-fetcher/dados/datasets/serie.md"] == f"{base}/datasets/serie.md"
    assert isinstance(
        dict(imp.arquivos)["fontes/p/x-fetcher/dados/datasets/serie.schema.json"], Path
    )


def test_link_de_edicao_aponta_para_o_ramo_principal_mesmo_lendo_uma_tag(
    dados_fetchers, repo_local, monkeypatch
):
    # Numa tag o GitHub não oferece o editor: o link "editar" vai sempre para `main`.
    docs = repo_local / "x-fetcher" / "docs"
    monkeypatch.setattr(dados_fetchers, "_docs_do_fetcher", lambda repo: (docs, "v1.2.3"))
    imp = dados_fetchers._importa(ENTRADA)
    assert imp is not None
    assert imp.tag == "v1.2.3"
    base = "https://github.com/Quantilica/x-fetcher/blob/main/docs"
    assert imp.edicoes == {
        "fontes/p/x-fetcher/dados/index.md": f"{base}/README.md",
        "fontes/p/x-fetcher/dados/datasets/sem-meta.md": f"{base}/datasets/sem-meta.md",
        "fontes/p/x-fetcher/dados/datasets/serie.md": f"{base}/datasets/serie.md",
    }
    assert all("/v1.2.3/" not in url for url in imp.edicoes.values())


def test_importa_sem_docs_ou_sem_readme_nao_importa(dados_fetchers, tmp_path, monkeypatch):
    monkeypatch.setenv("DADOS_FETCHERS_LOCAL", str(tmp_path))
    (tmp_path / "x-fetcher").mkdir()
    assert dados_fetchers._importa(ENTRADA) is None
    (tmp_path / "x-fetcher" / "docs").mkdir()
    assert dados_fetchers._importa(ENTRADA) is None


@pytest.fixture
def segredo(tmp_path):
    """Um arquivo fora do repositório do fetcher, que nenhum link simbólico pode expor."""
    arquivo = tmp_path / "segredo" / "token.txt"
    arquivo.parent.mkdir()
    arquivo.write_text("# conteúdo reservado\n", encoding="utf-8")
    return arquivo


@pytest.mark.parametrize("alvo", ["README.md", "datasets/serie.md", "datasets/serie.schema.json"])
def test_importa_recusa_arquivo_que_e_link_simbolico(dados_fetchers, repo_local, segredo, alvo):
    arquivo = repo_local / "x-fetcher" / "docs" / alvo
    arquivo.unlink()
    arquivo.symlink_to(segredo)
    with pytest.raises(RuntimeError, match="link simbólico"):
        dados_fetchers._importa(ENTRADA)


def test_importa_recusa_link_simbolico_mesmo_dentro_do_repositorio(dados_fetchers, repo_local):
    docs = repo_local / "x-fetcher" / "docs"
    (docs / "datasets" / "copia.md").symlink_to(docs / "datasets" / "serie.md")
    with pytest.raises(RuntimeError, match="link simbólico"):
        dados_fetchers._importa(ENTRADA)


def test_importa_recusa_pasta_datasets_que_e_link_simbolico(
    dados_fetchers, repo_local, segredo
):
    datasets = repo_local / "x-fetcher" / "docs" / "datasets"
    for arquivo in datasets.iterdir():
        arquivo.unlink()
    datasets.rmdir()
    (segredo.parent / "x.md").write_text("# fora\n", encoding="utf-8")
    datasets.symlink_to(segredo.parent, target_is_directory=True)
    with pytest.raises(RuntimeError, match="link simbólico"):
        dados_fetchers._importa(ENTRADA)


def test_importa_recusa_docs_que_e_link_simbolico(dados_fetchers, repo_local, segredo):
    docs = repo_local / "x-fetcher" / "docs"
    fora = repo_local / "outro-docs"
    docs.rename(fora)
    docs.symlink_to(fora, target_is_directory=True)
    with pytest.raises(RuntimeError, match="link simbólico"):
        dados_fetchers._importa(ENTRADA)


def test_arquivo_seguro_recusa_caminho_que_sai_do_repositorio(dados_fetchers, tmp_path):
    raiz = tmp_path / "repo"
    raiz.mkdir()
    (tmp_path / "fora.md").write_text("x", encoding="utf-8")
    assert dados_fetchers._arquivo_seguro(raiz / "dentro.md", raiz) == raiz / "dentro.md"
    with pytest.raises(RuntimeError, match="fora do repositório"):
        dados_fetchers._arquivo_seguro(raiz / ".." / "fora.md", raiz)


def test_link_simbolico_no_fetcher_so_avisa_sem_strict_e_falha_com_strict(
    dados_fetchers, repo_local, segredo, monkeypatch
):
    readme = repo_local / "x-fetcher" / "docs" / "README.md"
    readme.unlink()
    readme.symlink_to(segredo)
    config = {
        "nav": [{"x": "fontes/p/x-fetcher.md"}],
        "extra": {
            "registro_fetchers": [
                {
                    "repo": "https://github.com/Quantilica/x-fetcher",
                    "docs_pasta": "p",
                    "distribution": "x-fetcher",
                }
            ]
        },
    }
    dados_fetchers.on_config(config)  # sem strict: não publica os dados daquele fetcher
    assert config["nav"] == [{"x": "fontes/p/x-fetcher.md"}]
    assert dados_fetchers._importados == []
    monkeypatch.setenv("DADOS_FETCHERS_STRICT", "1")
    with pytest.raises(RuntimeError, match="link simbólico"):
        dados_fetchers.on_config(config)


def test_importa_ou_erro_devolve_a_excecao(dados_fetchers, monkeypatch):
    def quebra(entrada):
        raise RuntimeError("sem rede")

    monkeypatch.setattr(dados_fetchers, "_importa", quebra)
    importado, erro = dados_fetchers._importa_ou_erro(ENTRADA)
    assert importado is None
    assert str(erro) == "sem rede"


def test_entradas_saem_do_registro(dados_fetchers):
    config = {
        "extra": {
            "registro_fetchers": [
                {
                    "repo": "https://github.com/Quantilica/ibge-sidra-fetcher/",
                    "docs_pasta": "ibge",
                    "distribution": "ibge-sidra-fetcher",
                }
            ]
        }
    }
    assert dados_fetchers._entradas(config) == [
        {
            "repo": "ibge-sidra-fetcher",
            "pagina": "fontes/ibge/ibge-sidra-fetcher.md",
            "destino": "fontes/ibge/ibge-sidra-fetcher/dados",
        }
    ]


def test_entradas_falham_sem_o_registro_carregado(dados_fetchers):
    with pytest.raises(RuntimeError, match="registro"):
        dados_fetchers._entradas({"extra": {}})


# ---------------------------------------------------------------- on_config e on_page_context


def test_on_config_importa_e_poe_a_secao_na_nav(dados_fetchers, repo_local):
    config = {
        "nav": [{"Fontes": [{"x": "fontes/p/x-fetcher.md"}]}],
        "extra": {
            "registro_fetchers": [
                {
                    "repo": "https://github.com/Quantilica/x-fetcher",
                    "docs_pasta": "p",
                    "distribution": "x-fetcher",
                }
            ]
        },
    }
    dados_fetchers.on_config(config)
    secao = config["nav"][0]["Fontes"][0]["x"]
    assert secao[0] == "fontes/p/x-fetcher.md"
    assert list(secao[1]) == ["Dados"]


def _registro_com(*distribuicoes: str, repo: str = "x-fetcher") -> list[dict]:
    return [
        {
            "repo": f"https://github.com/Quantilica/{repo}",
            "docs_pasta": "p",
            "distribution": dist,
        }
        for dist in distribuicoes
    ]


def test_on_config_clona_uma_vez_o_repositorio_repetido_no_registro(
    dados_fetchers, tmp_path, monkeypatch
):
    monkeypatch.setattr(dados_fetchers, "CACHE", tmp_path / "cache")
    consultas, clones = [], []

    def tags(repo):
        consultas.append(repo)
        return "v1.0.0"

    def clona(repo, tag, destino):
        clones.append((repo, tag))
        (destino / "docs").mkdir(parents=True)
        (destino / "docs" / "README.md").write_text("# Dados\n\nTexto.\n", encoding="utf-8")

    monkeypatch.setattr(dados_fetchers, "ultima_tag", tags)
    monkeypatch.setattr(dados_fetchers, "_clona", clona)
    config = {
        "nav": [{"a": "fontes/p/x-a.md"}, {"b": "fontes/p/x-b.md"}, {"c": "fontes/p/y.md"}],
        "extra": {
            "registro_fetchers": [
                *_registro_com("x-a", "x-b"),
                *_registro_com("y", repo="y-fetcher"),
            ]
        },
    }
    dados_fetchers.on_config(config)
    assert sorted(clones) == [("x-fetcher", "v1.0.0"), ("y-fetcher", "v1.0.0")]
    assert sorted(consultas) == ["x-fetcher", "y-fetcher"]
    # As duas páginas do mesmo repositório recebem a seção "Dados".
    assert [list(item.values())[0][1].keys() for item in config["nav"]] == [{"Dados"}] * 3
    assert [i.entrada["pagina"] for i in dados_fetchers._importados] == [
        "fontes/p/x-a.md",
        "fontes/p/x-b.md",
        "fontes/p/y.md",
    ]


def test_on_config_falha_do_repositorio_repetido_vale_para_todas_as_entradas(
    dados_fetchers, tmp_path, monkeypatch
):
    monkeypatch.setattr(dados_fetchers, "CACHE", tmp_path / "cache")
    consultas = []

    def tags(repo):
        consultas.append(repo)
        raise RuntimeError("sem rede")

    monkeypatch.setattr(dados_fetchers, "ultima_tag", tags)
    config = {
        "nav": [{"a": "fontes/p/x-a.md"}, {"b": "fontes/p/x-b.md"}],
        "extra": {"registro_fetchers": _registro_com("x-a", "x-b")},
    }
    dados_fetchers.on_config(config)  # sem strict: só avisa
    assert consultas == ["x-fetcher"]  # não repete a consulta que já falhou
    assert config["nav"] == [{"a": "fontes/p/x-a.md"}, {"b": "fontes/p/x-b.md"}]
    monkeypatch.setenv("DADOS_FETCHERS_STRICT", "1")
    with pytest.raises(RuntimeError, match="sem rede"):
        dados_fetchers.on_config(config)


def test_on_config_strict_propaga_o_erro_e_sem_strict_so_avisa(
    dados_fetchers, repo_local, monkeypatch
):
    def quebra(entrada):
        raise RuntimeError("git fora do ar")

    monkeypatch.setattr(dados_fetchers, "_importa", quebra)
    config = {
        "nav": [{"x": "fontes/p/x-fetcher.md"}],
        "extra": {
            "registro_fetchers": [
                {
                    "repo": "https://github.com/Quantilica/x-fetcher",
                    "docs_pasta": "p",
                    "distribution": "x-fetcher",
                }
            ]
        },
    }
    dados_fetchers.on_config(config)  # sem strict: só avisa
    assert config["nav"] == [{"x": "fontes/p/x-fetcher.md"}]
    monkeypatch.setenv("DADOS_FETCHERS_STRICT", "1")
    with pytest.raises(RuntimeError, match="git fora do ar"):
        dados_fetchers.on_config(config)


def test_on_page_context_aponta_a_edicao_e_tira_a_data_do_build(dados_fetchers):
    dados_fetchers._edicoes.clear()
    dados_fetchers._edicoes["fontes/p/x.md"] = (
        "https://github.com/Quantilica/x/blob/main/docs/README.md"
    )
    meta = {
        "title": "T",
        "git_revision_date_localized": "14 dezembro 2026",
        "git_revision_date_localized_raw_iso_date": "2026-12-14",
        "git_creation_date_localized": "14 dezembro 2026",
        "git_site_revision_date_localized": "14 dezembro 2026",
    }
    page = SimpleNamespace(file=SimpleNamespace(src_uri="fontes/p/x.md"), meta=meta, edit_url=None)
    dados_fetchers.on_page_context({}, page, {}, None)
    assert page.edit_url == "https://github.com/Quantilica/x/blob/main/docs/README.md"
    assert page.meta == {"title": "T", "git_site_revision_date_localized": "14 dezembro 2026"}


def test_on_page_context_nao_mexe_nas_paginas_do_repositorio(dados_fetchers):
    dados_fetchers._edicoes.clear()
    meta = {"git_revision_date_localized": "x"}
    page = SimpleNamespace(file=SimpleNamespace(src_uri="quickstart.md"), meta=meta, edit_url="u")
    dados_fetchers.on_page_context({}, page, {}, None)
    assert page.edit_url == "u"
    assert page.meta == {"git_revision_date_localized": "x"}
