"""
Curva de Phillips brasileira — gráfico de docs/guias/receitas/curva-phillips.md.

Baixa IPCA YoY (SIDRA 1737/2265) e desocupação (SIDRA 6381/4099),
une por período e gera curva_phillips.svg.
"""

from pathlib import Path

import altair as alt
import polars as pl
from ibge_sidra_fetcher.fetcher import SidraClient
from ibge_sidra_fetcher.sidra import Formato, Parametro, Precisao

_DOCS_ASSETS = Path(__file__).resolve().parents[2] / "docs" / "assets" / "generated"


def _fetch_serie(client: SidraClient, agregado: str, variavel: str) -> pl.DataFrame:
    param = Parametro(
        agregado=agregado,
        territorios={"1": ["all"]},
        variaveis=[variavel],
        periodos=[],
        classificacoes={},
        formato=Formato.A,
        decimais={"": Precisao.M},
    )
    rows = client.get(param.url())
    df = pl.DataFrame(rows[1:])
    return df.select(
        pl.col("D3C").alias("periodo"),
        pl.col("V").cast(pl.Float64, strict=False).alias("valor"),
    ).drop_nulls()


def generate(out_dir: Path | None = None) -> None:
    target = out_dir or _DOCS_ASSETS
    target.mkdir(parents=True, exist_ok=True)

    print("SIDRA: baixando IPCA YoY e desemprego...")
    with SidraClient(timeout=60) as client:
        ipca = _fetch_serie(client, "1737", "2265").rename({"valor": "ipca_yoy"})
        desemprego = _fetch_serie(client, "6381", "4099").rename({"valor": "desemprego"})

    painel = ipca.join(desemprego, on="periodo", how="inner")
    print(f"  {painel.height} observações no painel.")

    chart = (
        alt.Chart(painel)
        .mark_circle(size=55, opacity=0.65)
        .encode(
            x=alt.X("desemprego:Q", title="Taxa de desocupação (%)"),
            y=alt.Y("ipca_yoy:Q", title="IPCA acumulado 12 meses (%)"),
            color=alt.Color(
                "periodo:O",
                title="Período",
                scale=alt.Scale(scheme="viridis"),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("periodo:O", title="Período"),
                alt.Tooltip("desemprego:Q", title="Desocupação (%)", format=".1f"),
                alt.Tooltip("ipca_yoy:Q", title="IPCA 12m (%)", format=".2f"),
            ],
        )
        .properties(
            width=580,
            height=380,
            title="Curva de Phillips brasileira — PNAD-C × IPCA",
        )
    )

    path = target / "curva_phillips.svg"
    chart.save(str(path))
    print(f"  curva_phillips.svg → {target}")
