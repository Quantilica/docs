"""
Curva de juros do Tesouro Direto: gráficos de docs/guias/receitas/yield-curve.md.

Lê o CSV de taxas já baixado pela CLI (ver ``_BAIXAR``) e gera três gráficos:
  - yield_curve_snapshot.svg  — curva num dia (último disponível)
  - yield_curve_selic.svg     — série temporal Tesouro Selic, taxa de compra
  - yield_curve_ipca.svg      — série temporal Tesouro IPCA+, taxa de compra
"""

from pathlib import Path

import altair as alt
import polars as pl
from tesouro_direto_fetcher import plot as td_plot
from tesouro_direto_fetcher import reader
from tesouro_direto_fetcher.constants import Column as C

_DATA_DIR = Path(__file__).resolve().parent / "_data" / "tesouro"
_BAIXAR = (
    "quantilica tesouro-direto sync taxas-dos-titulos-ofertados-pelo-tesouro-direto "
    "-o benchmarks/receitas/_data/tesouro"
)
_DOCS_ASSETS = Path(__file__).resolve().parents[2] / "docs" / "assets" / "generated"


def _latest_reference_date(df: pl.DataFrame) -> object:
    return df[C.REFERENCE_DATE.value].max()


def _yield_curve_snapshot(df: pl.DataFrame, out_dir: Path) -> None:
    """Plot do snapshot da curva de juros na data mais recente disponível."""
    latest = _latest_reference_date(df)
    snapshot = (
        df.filter(pl.col(C.REFERENCE_DATE.value) == latest)
        .select(C.BOND_TYPE.value, C.MATURITY_DATE.value, C.BUY_YIELD.value)
        .drop_nulls()
        .sort(C.MATURITY_DATE.value)
    )

    chart = (
        alt.Chart(snapshot)
        .mark_line(point=True)
        .encode(
            x=alt.X(f"{C.MATURITY_DATE.value}:T", title="Vencimento"),
            y=alt.Y(
                f"{C.BUY_YIELD.value}:Q",
                title="Taxa de compra (% a.a.)",
                scale=alt.Scale(zero=False),
            ),
            color=alt.Color(f"{C.BOND_TYPE.value}:N", title="Título"),
            tooltip=[
                alt.Tooltip(f"{C.BOND_TYPE.value}:N", title="Título"),
                alt.Tooltip(f"{C.MATURITY_DATE.value}:T", title="Vencimento"),
                alt.Tooltip(f"{C.BUY_YIELD.value}:Q", title="Taxa (%)", format=".2f"),
            ],
        )
        .properties(
            width=700,
            height=380,
            title=f"Curva de juros do Tesouro Direto — {latest}",
        )
    )

    path = out_dir / "yield_curve_snapshot.svg"
    chart.save(str(path))
    print(f"  yield_curve_snapshot.svg → {out_dir}")


def _yield_curve_serie(
    df: pl.DataFrame,
    bond_type: str,
    slug: str,
    out_dir: Path,
) -> None:
    chart = td_plot.plot_prices(df, bond_type=bond_type, variable=C.BUY_YIELD.value)
    path = out_dir / f"yield_curve_{slug}.svg"
    chart.save(str(path))
    print(f"  yield_curve_{slug}.svg → {out_dir}")


def generate(out_dir: Path | None = None) -> None:
    target = out_dir or _DOCS_ASSETS
    target.mkdir(parents=True, exist_ok=True)
    achados = list(_DATA_DIR.rglob("taxas-*.csv"))
    if not achados:
        raise SystemExit(f"Sem o CSV de taxas em {_DATA_DIR}. Baixe antes com: {_BAIXAR}")
    csv = max(achados, key=lambda p: p.stat().st_mtime)
    print(f"  lendo {csv.name}...")
    df = reader.read_prices(csv)

    _yield_curve_snapshot(df, target)
    _yield_curve_serie(df, bond_type="Tesouro Selic", slug="selic", out_dir=target)
    _yield_curve_serie(df, bond_type="Tesouro IPCA+", slug="ipca", out_dir=target)
