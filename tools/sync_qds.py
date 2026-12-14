"""Sincroniza os tokens do QDS e os assets da mascote a partir do repositório do design system.

A fonte canônica dos tokens (``qds/tokens.css``) e das ilustrações em SVG da gata
(``illustrations/gata/``) reside no repositório do design system. Este script
mantém a cópia usada no build estático de ``docs/``, necessária porque o CI deste
repositório faz checkout isolado.

O caminho do repositório do design system é obrigatório (``--design-system``).

Uso:
    uv run python tools/sync_qds.py --design-system <caminho>          # copia
    uv run python tools/sync_qds.py --design-system <caminho> --check  # confere (exit 1 se divergir)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

QDS_DIR = ROOT / "docs" / "styles" / "qds"
GATA_DIR = ROOT / "docs" / "assets" / "gata"
PARTIALS_DIR = ROOT / "overrides" / "partials"

#: arquivo em <design-system>/qds/ -> arquivo em docs/styles/qds/
QDS_FILES = {
    "tokens.css": "tokens.css",
}

#: arquivo em <design-system>/illustrations/gata/ -> mesmo nome em docs/assets/gata/
GATA_FILES = (
    "gata-icone-16.svg",
)

#: SVGs embutidos em overrides/partials/ (sem <use href>, compatível com navigation.instant)
PARTIAL_GATA_FILES = (
    "gata-linha.svg",
)

#: outros assets do design system -> docs/assets/
ASSET_FILES = {
    "logos/icon/quantilica-logo-icon.png": "logo.png",
}


def diverging_qds(design_system: Path) -> list[str]:
    """Arquivos CSS do QDS cuja cópia em docs diverge de ``<design-system>/qds``."""
    out = []
    for src_name, dst_name in QDS_FILES.items():
        src = design_system / "qds" / src_name
        dst = QDS_DIR / dst_name
        if not dst.exists() or src.read_bytes() != dst.read_bytes():
            out.append(f"qds/{src_name} -> docs/styles/qds/{dst_name}")
    return out


def diverging_gata(design_system: Path) -> list[str]:
    """SVGs da mascote cuja cópia em docs diverge de ``<design-system>/illustrations/gata``."""
    out = []
    for name in GATA_FILES:
        src = design_system / "illustrations" / "gata" / name
        dst = GATA_DIR / name
        if not dst.exists() or src.read_bytes() != dst.read_bytes():
            out.append(f"illustrations/gata/{name} -> docs/assets/gata/{name}")
    for name in PARTIAL_GATA_FILES:
        src = design_system / "illustrations" / "gata" / name
        dst = PARTIALS_DIR / name
        if not dst.exists() or src.read_bytes() != dst.read_bytes():
            out.append(f"illustrations/gata/{name} -> overrides/partials/{name}")
    return out


def diverging_assets(design_system: Path) -> list[str]:
    """Assets de marca cuja cópia em docs/assets diverge do design system."""
    out = []
    assets_dir = ROOT / "docs" / "assets"
    for src_rel, dst_name in ASSET_FILES.items():
        src = design_system / src_rel
        dst = assets_dir / dst_name
        if not dst.exists() or src.read_bytes() != dst.read_bytes():
            out.append(f"{src_rel} -> docs/assets/{dst_name}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--design-system",
        type=Path,
        required=True,
        metavar="CAMINHO",
        help="pasta do repositório do design system",
    )
    parser.add_argument("--check", action="store_true", help="só confere")
    args = parser.parse_args()

    qds = args.design_system / "qds"
    if not qds.is_dir():
        print(f"qds/ não encontrado em {qds}", file=sys.stderr)
        return 2

    pending = (
        diverging_qds(args.design_system)
        + diverging_gata(args.design_system)
        + diverging_assets(args.design_system)
    )
    if args.check:
        for item in pending:
            print(f"diverge: {item}")
        return 1 if pending else 0

    QDS_DIR.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name in QDS_FILES.items():
        (QDS_DIR / dst_name).write_bytes((qds / src_name).read_bytes())

    GATA_DIR.mkdir(parents=True, exist_ok=True)
    for name in GATA_FILES:
        (GATA_DIR / name).write_bytes(
            (args.design_system / "illustrations" / "gata" / name).read_bytes()
        )

    PARTIALS_DIR.mkdir(parents=True, exist_ok=True)
    for name in PARTIAL_GATA_FILES:
        (PARTIALS_DIR / name).write_bytes(
            (args.design_system / "illustrations" / "gata" / name).read_bytes()
        )

    assets_dir = ROOT / "docs" / "assets"
    for src_rel, dst_name in ASSET_FILES.items():
        (assets_dir / dst_name).write_bytes((args.design_system / src_rel).read_bytes())

    print(f"{len(pending)} arquivo(s) atualizado(s) a partir de {args.design_system}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
