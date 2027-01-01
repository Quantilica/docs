"""Os blocos Python de ``docs/conceitos/parquet-polars.md`` rodam como estão na página.

Cada bloco é executado numa pasta com arquivos sintéticos de mesmo nome e de mesmas
colunas que o texto cita. Um bloco que não roda é erro na página, não no teste.
"""

from __future__ import annotations

import datetime as dt
import random
import re
import sys
from enum import Enum
from pathlib import Path
from types import ModuleType
from typing import Any

import polars as pl
import pytest

PAGINA = Path(__file__).resolve().parents[1] / "docs" / "conceitos" / "parquet-polars.md"
_BLOCO = re.compile(r"^```python\n(.*?)^```", re.M | re.S)


def _blocos() -> list[Any]:
    texto = PAGINA.read_text(encoding="utf-8")
    return [
        pytest.param(
            m.group(1),
            texto.count("\n", 0, m.start()) + 2,
            id=f"linha-{texto.count(chr(10), 0, m.start()) + 2}",
        )
        for m in _BLOCO.finditer(texto)
    ]


class _Column(Enum):
    """Os nomes de coluna do tesouro-direto-fetcher que a página usa."""

    REFERENCE_DATE = "reference_date"
    BOND_TYPE = "bond_type"
    BUY_YIELD = "buy_yield"
    BUY_PRICE = "buy_price"


def _rais(n: int = 500) -> pl.DataFrame:
    rng = random.Random(42)  # noqa: S311 (dados sintéticos)
    return pl.DataFrame(
        {
            "employee_id": [f"{i:011d}" for i in range(n)],
            "year": [2023] * n,
            "state": [rng.choice(["SP", "RJ", "MG"]) for _ in range(n)],
            "sector": [rng.choice(["01", "02", "03"]) for _ in range(n)],
            "salary": [round(rng.uniform(1_320, 25_000), 2) for _ in range(n)],
            "tenure_days": [rng.randint(1, 7_000) for _ in range(n)],
        },
        schema_overrides={"year": pl.Int32, "tenure_days": pl.Int32},
    )


@pytest.fixture
def pasta(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    rais = _rais()
    rais.write_csv(tmp_path / "rais_2023.csv")
    for nome in ("rais_2021", "rais_2022", "rais_2023", "rais", "rais_combined"):
        rais.write_parquet(tmp_path / f"{nome}.parquet")
    (tmp_path / "PrecoTaxaTesouroDireto.csv").write_text(
        "Tipo Titulo;Data Base\nSelic;01/01/2024\n"
    )
    pl.DataFrame(
        {
            # território, variável, período e valor, como o SIDRA os devolve
            "D1C": ["1"] * 3,
            "D2C": ["2265"] * 3,
            "D3C": ["202401", "202402", "202403"],
            "V": ["100", "110", "..."],
        }
    ).write_parquet(tmp_path / "gdp_raw.parquet")
    pl.DataFrame({"period": ["202401"], "value": [1.0]}).write_parquet(tmp_path / "gdp.parquet")
    pl.DataFrame({"sector_code": ["01", "02", "03"], "sector_name": ["A", "B", "C"]}).write_csv(
        tmp_path / "cnae_sectors.csv"
    )
    (tmp_path / "data" / "tesouro").mkdir(parents=True)
    pl.DataFrame(
        {
            "reference_date": [dt.date(2024, 1, d) for d in (1, 2, 3)],
            "bond_type": ["Tesouro Selic"] * 3,
            "buy_yield": [0.1, 0.11, 0.12],
            "buy_price": [1.0, 2.0, 3.0],
        }
    ).write_parquet(tmp_path / "data" / "tesouro" / "precos.parquet")
    (tmp_path / "caged_data").mkdir()
    for mes in (1, 2):
        pl.DataFrame({"state": ["SP", "RJ"], "net_flow": [10, -3]}).write_parquet(
            tmp_path / "caged_data" / f"caged_2024_{mes:02d}.parquet"
        )
    constantes = ModuleType("tesouro_direto_fetcher.constants")
    constantes.Column = _Column  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "tesouro_direto_fetcher", ModuleType("tesouro_direto_fetcher"))
    monkeypatch.setitem(sys.modules, "tesouro_direto_fetcher.constants", constantes)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _roda(codigo: str) -> dict[str, Any]:
    escopo: dict[str, Any] = {}
    exec(compile(codigo, str(PAGINA), "exec"), escopo)  # noqa: S102 (código da nossa página)
    return escopo


@pytest.mark.parametrize(("codigo", "linha"), _blocos())
def test_bloco_da_pagina_roda(codigo: str, linha: int, pasta: Path) -> None:
    _roda(codigo)


def _bloco_com(trecho: str) -> str:
    achados = [
        m.group(1) for m in _BLOCO.finditer(PAGINA.read_text("utf-8")) if trecho in m.group(1)
    ]
    assert len(achados) == 1, trecho
    return achados[0]


def test_sidra_usa_a_coluna_de_periodo(pasta: Path) -> None:
    gdp = _roda(_bloco_com('"gdp_raw.parquet"'))["gdp"]
    assert gdp["period"].to_list() == ["202401", "202402", "202403"]
    assert gdp["growth"][1] == pytest.approx(0.1)


def test_join_com_a_tabela_de_setores_acha_os_nomes(pasta: Path) -> None:
    enriched = _roda(_bloco_com("cnae_sectors.csv"))["enriched"]
    assert enriched.height == 3
    assert set(enriched["sector_name"]) == {"A", "B", "C"}


def test_grupos_de_tempo_de_casa(pasta: Path) -> None:
    df = _roda(_bloco_com("tenure_group"))["df"]
    assert df["tenure_group"].null_count() == 0
    menor = df.filter(pl.col("tenure_days") < 90)["tenure_group"].unique().to_list()
    assert menor in ([], ["< 3 meses"])


def test_particao_por_estado(pasta: Path) -> None:
    sp = _roda(_bloco_com("partition_by"))["sp"]
    assert sp.height == _rais().filter(pl.col("state") == "SP").height
