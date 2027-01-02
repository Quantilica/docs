"""Sincroniza os tokens do QDS e os assets da mascote a partir do repositório do design system.

A fonte canônica dos tokens (``qds/tokens.css``) e das ilustrações em SVG da gata
(``illustrations/gata/``) reside no repositório do design system. Este script
mantém a cópia usada no build estático de ``docs/``, necessária porque o CI deste
repositório faz checkout isolado, e grava ``qds.lock.json`` com a versão do design
system e o sha256 de cada cópia. ``tests/test_qds_sync.py`` confere as cópias contra
a trava e, com o design system numa pasta ao lado, se a versão está atrasada.

Uso:
    uv run python tools/sync_qds.py --design-system <caminho>  # copia e reescreve a trava
    uv run python tools/sync_qds.py --check                    # confere as cópias e a trava
    uv run python tools/sync_qds.py --design-system <caminho> --check  # e a versão
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK_NAME = "qds.lock.json"

#: cópia neste repositório -> arquivo no design system
TARGETS = {
    "docs/styles/qds/tokens.css": "qds/tokens.css",
    "docs/assets/gata/gata-icone-16.svg": "illustrations/gata/gata-icone-16.svg",
    # SVG embutido em overrides/partials/ (sem <use href>, compatível com navigation.instant)
    "overrides/partials/gata-linha.svg": "illustrations/gata/gata-linha.svg",
    "docs/assets/logo.png": "logos/icon/quantilica-logo-icon.png",
}


def sha256(path: Path) -> str:
    """Mesmo cálculo do manifesto do design system: texto com fim de linha LF."""
    data = path.read_bytes()
    if path.suffix in {".css", ".js", ".svg"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def read_lock(root: Path = ROOT) -> dict:
    return json.loads((root / LOCK_NAME).read_text("utf-8"))


def find_design_system(root: Path = ROOT) -> Path | None:
    """Pasta vizinha com o manifesto do QDS, se houver."""
    found = sorted(root.parent.glob("*/qds/MANIFEST.json"))
    return found[0].parents[1] if found else None


def check_lock(root: Path = ROOT) -> list[str]:
    """Cópias que não batem com a trava. Não precisa do design system."""
    if not (root / LOCK_NAME).is_file():
        return [f"{LOCK_NAME} ausente"]
    locked = read_lock(root)["files"]
    out = []
    for dst in sorted(set(locked) | set(TARGETS)):
        entry = locked.get(dst)
        if entry is None or entry["source"] != TARGETS.get(dst):
            out.append(f"{dst}: trava e lista do script divergem")
        elif not (root / dst).is_file():
            out.append(f"{dst}: cópia ausente")
        elif sha256(root / dst) != entry["sha256"]:
            out.append(f"{dst}: cópia difere da trava")
    return out


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in text.split("."))


def check_upstream(design_system: Path, root: Path = ROOT) -> list[str]:
    """Trava em relação ao design system: versão atrasada ou fonte sem versão nova."""
    lock = read_lock(root)
    current = (design_system / "qds" / "VERSION").read_text("utf-8").strip()
    locked = lock["qds_version"]
    if _version(locked) < _version(current):
        return [f"QDS atrasado: a trava está em {locked}, o design system em {current}"]
    if _version(locked) > _version(current):
        return [f"design system desatualizado: {current}, e a trava está em {locked}"]
    return [
        f"{entry['source']}: mudou no design system sem versão nova"
        for entry in lock["files"].values()
        if sha256(design_system / entry["source"]) != entry["sha256"]
    ]


def sync(design_system: Path, root: Path = ROOT) -> int:
    """Copia e reescreve a trava; devolve quantas cópias mudaram."""
    manifest = json.loads((design_system / "qds" / "MANIFEST.json").read_text("utf-8"))
    # Confere tudo antes de escrever: nada é copiado pela metade.
    stale = [
        src for src in TARGETS.values() if manifest["files"].get(src) != sha256(design_system / src)
    ]
    if stale:
        raise SystemExit(
            f"manifesto do design system desatualizado ({', '.join(stale)}); rode lá "
            "`python scripts/qds_manifest.py --bump patch|minor|major`"
        )
    files, changed = {}, 0
    for dst, src in sorted(TARGETS.items()):
        target = root / dst
        data = (design_system / src).read_bytes()
        if not target.is_file() or target.read_bytes() != data:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            changed += 1
        files[dst] = {"source": src, "sha256": manifest["files"][src]}
    lock = {"qds_version": manifest["version"], "files": files}
    (root / LOCK_NAME).write_text(json.dumps(lock, indent=2) + "\n", "utf-8", newline="\n")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--design-system",
        type=Path,
        metavar="CAMINHO",
        help="pasta do repositório do design system (obrigatória para copiar)",
    )
    parser.add_argument("--check", action="store_true", help="só confere")
    args = parser.parse_args()
    source: Path | None = args.design_system
    if source is not None and not (source / "qds" / "MANIFEST.json").is_file():
        print(f"qds/MANIFEST.json não encontrado em {source}", file=sys.stderr)
        return 2

    if args.check:
        problems = check_lock()
        if source is not None and not problems:
            problems = check_upstream(source)
        for item in problems:
            print(f"diverge: {item}")
        return 1 if problems else 0

    if source is None:
        parser.error("--design-system é obrigatório para copiar")
    changed = sync(source)
    print(f"{changed} arquivo(s) atualizado(s); QDS {read_lock()['qds_version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
