"""Fixtures dos testes: carrega os hooks e as guardas por caminho (não são pacotes)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))  # `check_pages` importa `_registro` daqui


def _carrega(nome: str, caminho: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(nome, caminho)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome] = modulo
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="session")
def registro() -> ModuleType:
    return _carrega("hook_registro", ROOT / "hooks" / "registro.py")


@pytest.fixture(scope="session")
def dados_fetchers() -> ModuleType:
    return _carrega("hook_dados_fetchers", ROOT / "hooks" / "dados_fetchers.py")


@pytest.fixture(scope="session")
def llms_txt() -> ModuleType:
    return _carrega("hook_llms_txt", ROOT / "hooks" / "llms_txt.py")


@pytest.fixture(scope="session")
def gerar_tabelas() -> ModuleType:
    return _carrega("hook_gerar_tabelas", ROOT / "hooks" / "gerar_tabelas.py")


@pytest.fixture(scope="session")
def check_pages() -> ModuleType:
    return _carrega("tool_check_pages", ROOT / "tools" / "check_pages.py")


@pytest.fixture(scope="session")
def check_redirects() -> ModuleType:
    return _carrega("tool_check_redirects", ROOT / "tools" / "check_redirects.py")


@pytest.fixture(autouse=True)
def _ambiente_limpo(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nenhum teste usa rede nem lê o ambiente de quem roda."""
    for nome in (
        "REGISTRO_LOCAL",
        "REGISTRO_URL",
        "REGISTRO_TENTATIVAS",
        "REGISTRO_ESPERA",
        "DADOS_FETCHERS_LOCAL",
        "DADOS_FETCHERS_STRICT",
    ):
        monkeypatch.delenv(nome, raising=False)
