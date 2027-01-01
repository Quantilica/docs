"""hooks/gerar_tabelas.py: tabelas geradas das fontes irmãs e do registro."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

MODELO = """
CATEGORIES: dict[str, str] = {
    "parquet_corrompido": "Parquet que não abre",
    "cast_nulls_alto": "falhas de cast no rodapé acima do limite",
}
"""


def _raiz(tmp_path: Path) -> Path:
    analytics = tmp_path / "quantilica-analytics" / "src" / "quantilica" / "analytics"
    analytics.mkdir(parents=True)
    (analytics / "lake_audit_modelo.py").write_text(MODELO, encoding="utf-8")
    return tmp_path / "quantilica-analytics"


def test_categorias_auditoria_parseia_o_dicionario(gerar_tabelas, tmp_path):
    linhas = gerar_tabelas.categorias_auditoria(_raiz(tmp_path))
    assert [c for c, _, _ in linhas] == [
        "parquet_corrompido",
        "cast_nulls_alto",
        "dominio_inexistente",
    ]
    tabela = gerar_tabelas.tabela_categorias(linhas)
    assert "| `cast_nulls_alto` | falhas de cast no rodapé acima do limite |" in tabela


def test_categorias_sem_fonte_devolve_none(gerar_tabelas, tmp_path):
    assert gerar_tabelas.categorias_auditoria(tmp_path / "inexistente") is None


def test_tabela_pipelines_conta_do_manifest(gerar_tabelas, tmp_path):
    raiz = tmp_path / "quantilica-pipelines"
    raiz.mkdir()
    (raiz / "manifest.toml").write_text(
        '[pipelines.a]\npath = "macro/a"\ntheme = "macro"\nengine = "postgres"\n'
        '[pipelines.b]\npath = "ibge/x"\ntheme = "ibge"\nengine = "duckdb"\n',
        encoding="utf-8",
    )
    (raiz / "macro" / "a").mkdir(parents=True)
    (raiz / "macro" / "a" / "transform.toml").write_text("", encoding="utf-8")
    grupos, total, transforms = gerar_tabelas.contagem_pipelines(raiz)
    assert (total, transforms) == (2, 1)
    assert grupos["macro"] == grupos["ibge"] == 1
    assert "**2 pipelines registrados**" in gerar_tabelas.tabela_pipelines(
        (grupos, total, transforms)
    )


def test_tabela_sondas_conta_as_declaradas(gerar_tabelas):
    tabela = gerar_tabelas.tabela_sondas(
        [
            {"id": "a", "nome": "Fonte A", "health_url": "https://x/", "cadencia": "daily"},
            {"id": "b", "nome": "Fonte B", "health_url": None, "cadencia": "monthly"},
        ]
    )
    assert "**2 coletores**, **1 com sonda declarada**" in tabela
    assert "[https://x/](https://x/)" in tabela


def test_hook_substitui_so_o_bloco_marcado(gerar_tabelas, tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTILICA_ANALYTICS_DIR", str(_raiz(tmp_path)))
    pagina = SimpleNamespace(file=SimpleNamespace(src_path="guias/lake-maquina-nova.md"), url="x/")
    md = (
        "antes\n<!-- tabelas:inicio audit-categorias -->\n"
        "velho\n<!-- tabelas:fim audit-categorias -->\ndepois\n"
    )
    saida = gerar_tabelas.on_page_markdown(md, pagina, {}, None)
    assert "velho" not in saida
    assert "`dominio_inexistente`" in saida
    assert saida.startswith("antes\n") and saida.endswith("depois\n")


def test_tabela_editorial_funde_registro_e_observacoes(gerar_tabelas):
    tabela = gerar_tabelas.tabela_editorial(
        [
            {"id": "a", "nome": "Fonte A"},
            {"id": "b", "nome": "Fonte B"},
        ],
        [
            {
                "id": "a",
                "label": "Fonte A (host)",
                "status": "✅ estável",
                "data": "2026-12-14",
                "observacao": "respondeu 200",
            },
            {
                "id": "a",
                "label": "Fonte A espelho",
                "status": "⚠️ intermitente",
                "data": "2026-12-14",
                "observacao": "cai à tarde",
            },
        ],
    )
    assert tabela.count("Fonte A") == 2
    assert "⬜ não verificado" in tabela and "`b`" in tabela


def test_detalhe_pipelines_do_manifesto_e_transforms(gerar_tabelas, tmp_path):
    raiz = tmp_path / "quantilica-pipelines"
    (raiz / "macro" / "juros").mkdir(parents=True)
    (raiz / "macro" / "juros" / "transform.toml").write_text(
        '[[table]]\nname = "juros"\nschema = "analytics"\n', encoding="utf-8"
    )
    (raiz / "ibge" / "precos" / "snipc").mkdir(parents=True)
    (raiz / "ibge" / "precos" / "snipc" / "transform.toml").write_text("", encoding="utf-8")
    (raiz / "manifest.toml").write_text(
        '[pipelines.macro_juros]\npath = "macro/juros"\ntheme = "macro"\n'
        'engine = "postgres"\ndescription = "Juros"\n',
        encoding="utf-8",
    )
    blocos = gerar_tabelas.tabelas_detalhe_pipelines(raiz)
    assert blocos is not None
    assert "`macro/juros` | Juros | `analytics.juros`" in blocos["pipelines-macro"]
    assert "`ibge/precos` (1) | `snipc`" in blocos["pipelines-ibge"]


def test_hook_sem_fonte_mantem_o_fallback(gerar_tabelas, tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTILICA_ANALYTICS_DIR", str(tmp_path / "nada"))
    pagina = SimpleNamespace(file=SimpleNamespace(src_path="guias/lake-maquina-nova.md"), url="x/")
    md = (
        "<!-- tabelas:inicio audit-categorias -->\n"
        "fallback\n<!-- tabelas:fim audit-categorias -->\n"
    )
    assert gerar_tabelas.on_page_markdown(md, pagina, {}, None) == md
