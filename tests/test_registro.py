"""hooks/registro.py: funções puras (sem rede)."""

from __future__ import annotations

import hashlib
import json
import urllib.error

import pytest


def coletor(id_, pasta="ibge", **extra):
    return {
        "id": id_,
        "distribution": f"{id_}-fetcher",
        "nome": f"Coletor {id_}",
        "docs_pasta": pasta,
        "aliases": [],
        **extra,
    }


def registro_assinado(registro, fetchers, **extra):
    doc = {"version": 2, "fetchers": fetchers, **extra}
    doc["sha256"] = registro._sha256(doc)
    return doc


# ---------------------------------------------------------------- _sha256


def test_sha256_e_do_json_canonico(registro):
    doc = {"version": 2, "fetchers": [{"b": 1, "a": "é"}], "sha256": "ignorado"}
    canon = '{"fetchers":[{"a":"é","b":1}],"version":2}'
    assert registro._sha256(doc) == hashlib.sha256(canon.encode("utf-8")).hexdigest()


def test_sha256_ignora_a_ordem_das_chaves_e_campos_extras(registro):
    a = {"version": 2, "fetchers": [{"x": 1, "y": 2}], "sha256": "a"}
    b = {"fetchers": [{"y": 2, "x": 1}], "version": 2, "extra": True}
    assert registro._sha256(a) == registro._sha256(b)


def test_sha256_muda_com_os_coletores(registro):
    a = {"version": 2, "fetchers": [{"x": 1}]}
    b = {"version": 2, "fetchers": [{"x": 2}]}
    assert registro._sha256(a) != registro._sha256(b)


# ---------------------------------------------------------------- organiza


GRUPOS = [
    {"pasta": "ibge", "titulo": "IBGE", "ordem": ["sidra", {"Extra": "x.md"}]},
    {"pasta": "bcb", "titulo": "BCB"},
]


def test_organiza_segue_a_ordem_e_poe_o_resto_por_id(registro):
    fetchers = [
        coletor("b", "bcb"),
        coletor("zeta"),
        coletor("sidra"),
        coletor("alfa"),
        coletor("a", "bcb"),
    ]
    saida = registro.organiza(fetchers, GRUPOS)
    assert [g["pasta"] for g in saida] == ["ibge", "bcb"]
    ibge = saida[0]
    assert [i["id"] if "id" in i else i for i in ibge["itens"]] == [
        "sidra",
        {"Extra": "x.md"},
        "alfa",
        "zeta",
    ]
    assert [f["id"] for f in ibge["fetchers"]] == ["sidra", "alfa", "zeta"]
    assert [f["id"] for f in saida[1]["fetchers"]] == ["a", "b"]


def test_organiza_aceita_apelido_na_ordem(registro):
    grupos = [{"pasta": "ibge", "titulo": "IBGE", "ordem": ["sidra-antigo"]}]
    fetchers = [coletor("ibge-sidra", aliases=["sidra-antigo"]), coletor("outro")]
    saida = registro.organiza(fetchers, grupos)
    assert [f["id"] for f in saida[0]["fetchers"]] == ["ibge-sidra", "outro"]


def test_organiza_falha_com_pasta_sem_grupo(registro):
    with pytest.raises(registro.RegistroError, match="sem grupo.*clima"):
        registro.organiza([coletor("a", "clima")], [{"pasta": "ibge", "titulo": "IBGE"}])


def test_organiza_falha_com_grupo_vazio(registro):
    with pytest.raises(registro.RegistroError, match="sem nenhum coletor"):
        registro.organiza(
            [coletor("a")],
            [{"pasta": "ibge", "titulo": "IBGE"}, {"pasta": "bcb", "titulo": "BCB"}],
        )


def test_organiza_falha_se_a_ordem_cita_id_inexistente(registro):
    grupos = [{"pasta": "ibge", "titulo": "IBGE", "ordem": ["fantasma"]}]
    with pytest.raises(registro.RegistroError, match="fantasma"):
        registro.organiza([coletor("a")], grupos)


def test_organiza_ignora_coletor_sem_docs_pasta(registro):
    saida = registro.organiza(
        [coletor("a"), coletor("b", None)], [{"pasta": "ibge", "titulo": "IBGE"}]
    )
    assert [f["id"] for f in saida[0]["fetchers"]] == ["a"]


# ---------------------------------------------------------------- monta_nav


def test_monta_nav_troca_a_sentinela_em_qualquer_nivel(registro):
    grupos = registro.organiza([coletor("sidra")], [{"pasta": "ibge", "titulo": "IBGE"}])
    nav = ["index.md", {"Fontes": ["fontes/index.md", "registro:fetchers"]}, {"Fim": "fim.md"}]
    registro.monta_nav(nav, grupos)
    assert nav[1] == {
        "Fontes": [
            "fontes/index.md",
            {"IBGE": ["fontes/ibge/index.md", {"sidra-fetcher": "fontes/ibge/sidra-fetcher.md"}]},
        ]
    }
    assert "registro:fetchers" not in json.dumps(nav)


def test_monta_nav_mantem_itens_literais_da_ordem(registro):
    grupos = registro.organiza(
        [coletor("a")], [{"pasta": "ibge", "titulo": "IBGE", "ordem": [{"Ref": "ref.md"}, "a"]}]
    )
    nav = ["registro:fetchers"]
    registro.monta_nav(nav, grupos)
    assert nav[0]["IBGE"][1:] == [{"Ref": "ref.md"}, {"a-fetcher": "fontes/ibge/a-fetcher.md"}]


def test_monta_nav_falha_sem_sentinela(registro):
    with pytest.raises(registro.RegistroError, match="registro:fetchers"):
        registro.monta_nav(["index.md", {"A": ["a.md"]}], [])


# ---------------------------------------------------------------- redirects


def test_redirects_do_historico(registro):
    f = coletor("sidra", historico=[{"distribution": "sidra-fetcher"}])
    f["distribution"] = "ibge-sidra-fetcher"
    assert registro.redirects_do_historico([f, coletor("x", None)]) == {
        "fontes/ibge/sidra-fetcher.md": "fontes/ibge/ibge-sidra-fetcher.md"
    }


def test_mescla_redirects_junta_os_mapas(registro):
    assert registro.mescla_redirects({"a.md": "b.md"}, {"c.md": "d.md"}) == {
        "a.md": "b.md",
        "c.md": "d.md",
    }


def test_mescla_redirects_aceita_o_mesmo_destino(registro):
    assert registro.mescla_redirects({"a.md": "b.md"}, {"a.md": "b.md"}) == {"a.md": "b.md"}


def test_mescla_redirects_falha_com_destinos_diferentes(registro):
    with pytest.raises(registro.RegistroError, match="a.md"):
        registro.mescla_redirects({"a.md": "b.md"}, {"a.md": "outro.md"})


def test_mescla_redirects_nao_altera_as_entradas(registro):
    manuais = {"a.md": "b.md"}
    registro.mescla_redirects(manuais, {"c.md": "d.md"})
    assert manuais == {"a.md": "b.md"}


# ---------------------------------------------------------------- aplica_blocos


@pytest.fixture
def grupos(registro):
    return registro.organiza(
        [coletor("sidra"), coletor("pnad")],
        [
            {
                "pasta": "ibge",
                "titulo": "IBGE",
                "curto": "IBGE curto",
                "fonte": "IBGE",
                "ordem": ["sidra"],
            }
        ],
    )


PAGINA_FONTES = (
    "# Fontes\n\n"
    "<!-- registro:inicio tabela-fontes -->\nvelho\n<!-- registro:fim tabela-fontes -->\n\n"
    "fim\n"
)


def test_aplica_blocos_regera_a_tabela_com_marcadores(registro, grupos):
    saida = registro.aplica_blocos(PAGINA_FONTES, "fontes/index.md", grupos, marcadores=True)
    assert saida.startswith("# Fontes\n\n<!-- registro:inicio tabela-fontes -->\n")
    assert "<!-- registro:fim tabela-fontes -->\n\nfim\n" in saida
    linha = (
        "| [IBGE curto](ibge/index.md) "
        "| [sidra-fetcher](ibge/sidra-fetcher.md), [pnad-fetcher](ibge/pnad-fetcher.md) "
        "| IBGE |"
    )
    assert linha in saida
    assert "velho" not in saida


def test_aplica_blocos_sem_marcadores_devolve_so_o_conteudo(registro, grupos):
    saida = registro.aplica_blocos(PAGINA_FONTES, "fontes/index.md", grupos, marcadores=False)
    assert "registro:" not in saida
    assert "| Domínio | Coletores | Fonte oficial |" in saida


def test_aplica_blocos_e_idempotente(registro, grupos):
    um = registro.aplica_blocos(PAGINA_FONTES, "fontes/index.md", grupos, marcadores=True)
    dois = registro.aplica_blocos(um, "fontes/index.md", grupos, marcadores=True)
    assert um == dois


def test_aplica_blocos_lista_os_coletores_da_pasta(registro, grupos):
    texto = "<!-- registro:inicio coletores -->\n<!-- registro:fim coletores -->\n"
    saida = registro.aplica_blocos(texto, "fontes/ibge/index.md", grupos, marcadores=False)
    assert "- **[sidra-fetcher](sidra-fetcher.md)** — Coletor sidra" in saida
    assert "- **[pnad-fetcher](pnad-fetcher.md)** — Coletor pnad" in saida


def test_aplica_blocos_falha_com_bloco_desconhecido_na_pagina(registro, grupos):
    texto = "<!-- registro:inicio tabela-fontes -->\n<!-- registro:fim tabela-fontes -->\n"
    with pytest.raises(registro.RegistroError, match="desconhecido"):
        registro.aplica_blocos(texto, "quickstart.md", grupos, marcadores=True)


def test_aplica_blocos_deixa_paginas_sem_marcador_como_estao(registro, grupos):
    assert (
        registro.aplica_blocos("só texto\n", "quickstart.md", grupos, marcadores=True)
        == "só texto\n"
    )


# ---------------------------------------------------------------- le_registro


def test_le_registro_aceita_documento_valido(registro):
    doc = registro_assinado(registro, [coletor("a")])
    assert registro.le_registro(json.dumps(doc), "teste") == doc["fetchers"]


@pytest.mark.parametrize(
    ("bruto", "msg"),
    [
        ("não é json", "não é JSON"),
        ("[]", "esperado um objeto"),
        (json.dumps({"version": 1, "fetchers": [], "sha256": ""}), "formato 1"),
    ],
)
def test_le_registro_recusa_documento_invalido(registro, bruto, msg):
    with pytest.raises(registro.RegistroError, match=msg):
        registro.le_registro(bruto, "teste")


def test_le_registro_recusa_sha256_que_nao_bate(registro):
    doc = registro_assinado(registro, [coletor("a")])
    doc["fetchers"][0]["nome"] = "adulterado"
    with pytest.raises(registro.RegistroError, match="sha256"):
        registro.le_registro(json.dumps(doc), "teste")


def test_le_registro_recusa_registro_sem_coletores(registro):
    with pytest.raises(registro.RegistroError, match="sem coletores"):
        registro.le_registro(json.dumps(registro_assinado(registro, [])), "teste")


def test_le_registro_recusa_coletor_sem_campo_obrigatorio(registro):
    f = coletor("a")
    del f["docs_pasta"]
    with pytest.raises(registro.RegistroError, match="docs_pasta"):
        registro.le_registro(json.dumps(registro_assinado(registro, [f])), "teste")


def test_carregar_registro_usa_o_arquivo_local(registro, tmp_path, monkeypatch):
    arquivo = tmp_path / "registry.json"
    arquivo.write_text(json.dumps(registro_assinado(registro, [coletor("a")])), encoding="utf-8")
    monkeypatch.setenv("REGISTRO_LOCAL", str(arquivo))
    assert [f["id"] for f in registro.carregar_registro()] == ["a"]


# ---------------------------------------------------------------- _baixa


class _Resposta:
    def __init__(self, corpo: bytes):
        self.corpo = corpo

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self.corpo


def test_baixa_devolve_o_corpo(registro, monkeypatch):
    monkeypatch.setattr(registro.urllib.request, "urlopen", lambda *a, **k: _Resposta(b"ok"))
    assert registro._baixa("https://exemplo.test/registry.json") == b"ok"


def test_baixa_tenta_de_novo_e_espera_cada_vez_mais(registro, monkeypatch):
    chamadas, esperas = [], []

    def urlopen(*a, **k):
        chamadas.append(1)
        if len(chamadas) < 3:
            raise urllib.error.URLError("fora do ar")
        return _Resposta(b"ok")

    monkeypatch.setattr(registro.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(registro.time, "sleep", esperas.append)
    assert registro._baixa("https://exemplo.test/r.json") == b"ok"
    assert len(chamadas) == 3
    assert esperas == [1, 2]


def test_baixa_nao_espera_depois_da_ultima_tentativa(registro, monkeypatch):
    esperas = []

    def urlopen(*a, **k):
        raise TimeoutError("lento")

    monkeypatch.setattr(registro.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(registro.time, "sleep", esperas.append)
    with pytest.raises(registro.RegistroError, match="indisponível"):
        registro._baixa("https://exemplo.test/r.json")
    assert esperas == [1, 2]  # 3 tentativas, 2 esperas


def test_baixa_respeita_o_ambiente(registro, monkeypatch):
    esperas, chamadas = [], []

    def urlopen(*a, **k):
        chamadas.append(1)
        raise OSError("sem rede")

    monkeypatch.setattr(registro.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(registro.time, "sleep", esperas.append)
    monkeypatch.setenv("REGISTRO_TENTATIVAS", "2")
    monkeypatch.setenv("REGISTRO_ESPERA", "5")
    with pytest.raises(registro.RegistroError):
        registro._baixa("https://exemplo.test/r.json")
    assert len(chamadas) == 2
    assert esperas == [5]


def test_baixa_recusa_url_que_nao_e_https(registro):
    with pytest.raises(registro.RegistroError, match="https"):
        registro._baixa("file:///etc/passwd")


def test_baixar_registro_grava_o_arquivo_validado(registro, tmp_path, monkeypatch):
    doc = registro_assinado(registro, [coletor("a"), coletor("b")])
    monkeypatch.setattr(registro, "_baixa", lambda url: json.dumps(doc).encode())
    destino = tmp_path / "sub" / "registry.json"
    assert registro.baixar_registro(destino) == 2
    assert json.loads(destino.read_text(encoding="utf-8")) == doc
