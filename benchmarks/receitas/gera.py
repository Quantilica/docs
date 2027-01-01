"""Regera os gráficos das receitas do site com dados baixados na hora.

Precisa de rede e dos coletores de cada receita (ver benchmarks/README.md). Uso::

    python benchmarks/receitas/gera.py --only phillips
"""

from __future__ import annotations

import argparse
import importlib
from pathlib import Path

# nome -> módulo desta pasta (importado só quando pedido: cada um tem o seu coletor)
GRAFICOS = {
    "yield_curve": "yield_curve",
    "phillips": "curva_phillips",
    "taxa_real": "taxa_real_selic",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Gráficos das receitas do site")
    parser.add_argument("--out-dir", type=Path, default=None, help="padrão: docs/assets/generated/")
    parser.add_argument("--only", choices=[*GRAFICOS, "all"], default="all")
    args = parser.parse_args()
    for nome in GRAFICOS if args.only == "all" else [args.only]:
        print(f"[{nome}]")
        importlib.import_module(GRAFICOS[nome]).generate(args.out_dir)


if __name__ == "__main__":
    main()
