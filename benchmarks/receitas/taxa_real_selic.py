"""
Taxa real ex-post (IPCA x Selic) — gráfico de docs/guias/receitas/taxa-real-ipca-selic.md.

Baixa IPCA mensal (SGS 433) e Selic acumulada no mês (SGS 4390), une por
competência e gera taxa_real_selic.svg (nominal x real em 12 meses) + imprime
o painel recente.

Nota metodológica: a série 11 (Selic meta) é diária na API SGS; para a taxa
real mensal ex-post o par correto é 433 (IPCA % a.m.) com 4390 (Selic
acumulada no mês, % a.m.).
"""

from pathlib import Path

import altair as alt
import polars as pl
from bcb_sgs_fetcher.data import SgsDataClient

_DOCS_ASSETS = Path(__file__).resolve().parents[2] / "docs" / "assets" / "generated"

IPCA_SERIE = 433
SELIC_SERIE = 4390


def _fetch(client: SgsDataClient, series_id: int, name: str) -> pl.DataFrame:
    points = client.fetch_series_data(series_id)
    rows = [(p.date, p.value) for p in points if p.value is not None]
    return (
        pl.DataFrame({"date": [d for d, _ in rows], name: [float(v) for _, v in rows]})
        .with_columns(pl.col("date").cast(pl.Date))
        .sort("date")
    )


def _acum12(expr: pl.Expr) -> pl.Expr:
    """Produto acumulado de (1 + taxa/100) nos últimos 12 meses, em %."""
    log_cum = ((1 + expr / 100).log()).cum_sum()
    return (log_cum - log_cum.shift(12)).exp().sub(1).mul(100)


def build_panel() -> pl.DataFrame:
    with SgsDataClient(timeout=60) as client:
        ipca = _fetch(client, IPCA_SERIE, "ipca_m")
        selic = _fetch(client, SELIC_SERIE, "selic_m")

    painel = ipca.join(selic, on="date", how="inner").sort("date")
    return painel.with_columns(
        (((1 + pl.col("selic_m") / 100) / (1 + pl.col("ipca_m") / 100)) - 1)
        .mul(100)
        .alias("real_m"),
        _acum12(pl.col("ipca_m")).alias("ipca_12m"),
        _acum12(pl.col("selic_m")).alias("selic_12m"),
    ).with_columns(
        ((1 + pl.col("selic_12m") / 100) / (1 + pl.col("ipca_12m") / 100) - 1)
        .mul(100)
        .alias("real_12m"),
    )


def generate(out_dir: Path | None = None) -> None:
    target = out_dir or _DOCS_ASSETS
    target.mkdir(parents=True, exist_ok=True)

    print("SGS: baixando IPCA mensal (433) e Selic acumulada no mês (4390)...")
    painel = build_panel()
    print(f"  {painel.height} competências no painel.")
    print(painel.select("date", "ipca_m", "selic_m", "real_12m").tail(12))

    plot = painel.drop_nulls("real_12m").unpivot(
        on=["ipca_12m", "selic_12m", "real_12m"], index="date"
    )
    chart = (
        alt.Chart(plot)
        .mark_line()
        .encode(
            x=alt.X("date:T", title="Competência"),
            y=alt.Y("value:Q", title="Taxa acumulada em 12 meses (%)"),
            color=alt.Color(
                "variable:N",
                title="Série",
                scale=alt.Scale(
                    domain=["ipca_12m", "selic_12m", "real_12m"],
                    range=["#e15728", "#2c5f9e", "#2ca02c"],
                ),
            ),
            tooltip=[
                alt.Tooltip("date:T", title="Mês"),
                alt.Tooltip("variable:N", title="Série"),
                alt.Tooltip("value:Q", title="12m (%)", format=".2f"),
            ],
        )
        .properties(
            width=620,
            height=380,
            title="Taxa real ex-post — Selic × IPCA (12 meses)",
        )
    )

    path = target / "taxa_real_selic.svg"
    chart.save(str(path))
    print(f"  taxa_real_selic.svg → {target}")


if __name__ == "__main__":
    generate()
