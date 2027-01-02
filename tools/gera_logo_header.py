"""Gera as versões pequenas do logo usadas no site.

O `logo.png` (512 px, copiado do design system por `tools/sync_qds.py`) é pesado
para o uso que o site faz dele. O cabeçalho, em 24 px, usa `logo-header.png`
(96 px, paleta reduzida); a página inicial, em 160 px, usa `logo-160.webp`,
`logo-320.webp` e `logo-480.webp` (telas 1x, 2x e 3x).

Uso:
    uv run python tools/gera_logo_header.py           # regera os arquivos
    uv run python tools/gera_logo_header.py --check   # falha se algum estiver desatualizado
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
ORIGEM = ROOT / "docs" / "assets" / "logo.png"
DESTINO = ROOT / "docs" / "assets" / "logo-header.png"
LADO = 96
LADOS_INICIAL = (160, 320, 480)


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


def gera_webp(lado: int, origem: Path = ORIGEM) -> bytes:
    """WebP com `lado` x `lado` px, transparente."""
    with Image.open(origem) as img:
        reduzida = img.convert("RGBA").resize((lado, lado), Image.Resampling.LANCZOS)
    saida = io.BytesIO()
    reduzida.save(saida, format="WEBP", quality=90, method=6)
    return saida.getvalue()


def equivale(gravado: bytes, novo: bytes) -> bool:
    """Mesma imagem, sem exigir os mesmos bytes: o compactador varia com a máquina."""
    with Image.open(io.BytesIO(gravado)) as x, Image.open(io.BytesIO(novo)) as y:
        # Sobre branco: a cor de um pixel transparente não conta.
        x, y = (
            Image.alpha_composite(Image.new("RGBA", i.size, "white"), i.convert("RGBA"))
            for i in (x, y)
        )
    if x.size != y.size:
        return False
    return max(ImageStat.Stat(ImageChops.difference(x, y)).mean) < 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera as versões pequenas do logo.")
    parser.add_argument("--check", action="store_true", help="só confere")
    args = parser.parse_args(argv)
    saidas = {DESTINO: gera()}
    saidas.update({DESTINO.with_name(f"logo-{n}.webp"): gera_webp(n) for n in LADOS_INICIAL})
    codigo = 0
    for destino, novo in saidas.items():
        nome = destino.relative_to(ROOT)
        if not args.check:
            destino.write_bytes(novo)
            print(f"{nome}: {len(novo)} bytes")
        elif not destino.exists() or not equivale(destino.read_bytes(), novo):
            print(f"{nome} desatualizado: rode tools/gera_logo_header.py")
            codigo = 1
    return codigo


if __name__ == "__main__":
    sys.exit(main())
