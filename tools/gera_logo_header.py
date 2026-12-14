"""Gera `docs/assets/logo-header.png`, a versão pequena do logo usada no cabeçalho.

O cabeçalho mostra o logo em 24 px; o `logo.png` (512 px, copiado do design system
por `tools/sync_qds.py`) é pesado para isso. A versão do cabeçalho tem 96 px
(4x, para telas de alta densidade) e a paleta reduzida.

Uso:
    uv run python tools/gera_logo_header.py           # regera o arquivo
    uv run python tools/gera_logo_header.py --check   # falha se estiver desatualizado
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ORIGEM = ROOT / "docs" / "assets" / "logo.png"
DESTINO = ROOT / "docs" / "assets" / "logo-header.png"
LADO = 96


def gera(origem: Path = ORIGEM, lado: int = LADO) -> bytes:
    """PNG com `lado` x `lado` px, transparente, em até 256 cores e otimizado."""
    with Image.open(origem) as img:
        reduzida = img.convert("RGBA").resize((lado, lado), Image.Resampling.LANCZOS)
    paleta = reduzida.quantize(
        colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE
    )
    saida = io.BytesIO()
    paleta.save(saida, format="PNG", optimize=True)
    return saida.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera o logo pequeno do cabeçalho.")
    parser.add_argument("--check", action="store_true", help="só confere")
    args = parser.parse_args(argv)
    novo = gera()
    if args.check:
        if not DESTINO.exists() or DESTINO.read_bytes() != novo:
            print(f"{DESTINO.relative_to(ROOT)} desatualizado: rode tools/gera_logo_header.py")
            return 1
        return 0
    DESTINO.write_bytes(novo)
    print(f"{DESTINO.relative_to(ROOT)}: {len(novo)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
