"""As cópias do design system batem com ``qds.lock.json``.

A trava roda sempre, inclusive no CI deste repositório: edição feita direto na cópia
reprova. Com o design system numa pasta ao lado, confere também se a versão está
atrasada.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import ModuleType

import pytest
from conftest import ROOT, _carrega

CSS = "docs/styles/qds/tokens.css"


@pytest.fixture(scope="module")
def sync_qds() -> ModuleType:
    return _carrega("tool_sync_qds", ROOT / "tools" / "sync_qds.py")


def test_copias_batem_com_a_trava(sync_qds):
    problems = sync_qds.check_lock()
    assert not problems, (
        "cópia do design system editada ou trava velha; edite na fonte e rode "
        f"`tools/sync_qds.py`: {problems}"
    )


def test_trava_nao_esta_atrasada(sync_qds):
    design_system = sync_qds.find_design_system()
    if design_system is None:
        pytest.skip("design system com manifesto ausente ao lado")
    problems = sync_qds.check_upstream(design_system)
    assert not problems, f"rode `tools/sync_qds.py`: {problems}"


def _publica(sync_qds, design_system: Path, version: str) -> None:
    files = {src: sync_qds.sha256(design_system / src) for src in sync_qds.TARGETS.values()}
    (design_system / "qds" / "VERSION").write_text(version + "\n")
    (design_system / "qds" / "MANIFEST.json").write_text(
        json.dumps({"version": version, "files": files})
    )


@pytest.fixture
def copia(sync_qds, tmp_path):
    """Site e design system de mentira, em dia, montados a partir das cópias reais."""
    root, design_system = tmp_path / "site", tmp_path / "fonte"
    for dst, src in sync_qds.TARGETS.items():
        for path in (root / dst, design_system / src):
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / dst, path)
    _publica(sync_qds, design_system, "1.0.0")
    sync_qds.sync(design_system, root)
    return root, design_system


def test_edicao_na_copia_reprova_sem_a_fonte(sync_qds, copia):
    root, design_system = copia
    assert sync_qds.find_design_system(root) == design_system
    shutil.rmtree(design_system)
    assert sync_qds.check_lock(root) == []
    (root / CSS).write_text("/* outro */")
    assert sync_qds.check_lock(root) == [f"{CSS}: cópia difere da trava"]


def test_versao_atrasada_e_sincronia(sync_qds, copia):
    root, design_system = copia
    assert sync_qds.check_upstream(design_system, root) == []
    (design_system / "qds" / "tokens.css").write_text("/* novo */")
    assert sync_qds.check_upstream(design_system, root) == [
        "qds/tokens.css: mudou no design system sem versão nova"
    ]
    with pytest.raises(SystemExit, match="manifesto"):
        sync_qds.sync(design_system, root)
    _publica(sync_qds, design_system, "1.0.1")
    assert sync_qds.check_upstream(design_system, root) == [
        "QDS atrasado: a trava está em 1.0.0, o design system em 1.0.1"
    ]
    assert sync_qds.sync(design_system, root) == 1
    assert sync_qds.check_lock(root) == []
    assert sync_qds.check_upstream(design_system, root) == []
