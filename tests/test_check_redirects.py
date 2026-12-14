"""tools/check_redirects.py: confere o site construído contra o mapa de redirects."""

from __future__ import annotations

from types import SimpleNamespace

REDIRECT = '<html><script>window.location.href="../novo/"</script></html>'


def hook_falso(mapa):
    return SimpleNamespace(
        carregar_registro=lambda: [],
        redirects_completos=lambda fetchers: mapa,
    )


def pagina(site, caminho, texto="<html></html>"):
    destino = site / caminho / "index.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")


def test_url_dir(check_redirects):
    assert check_redirects._url_dir("a/b.md") == "a/b"
    assert check_redirects._url_dir("a/index.md") == "a"


def test_main_ok(check_redirects, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(
        check_redirects, "carrega_hook", lambda: hook_falso({"velho.md": "novo.md"})
    )
    pagina(tmp_path, "velho", REDIRECT)
    pagina(tmp_path, "novo")
    assert check_redirects.main(str(tmp_path)) == 0
    assert "1 redirect(s) conferido(s), 0 erro(s)" in capsys.readouterr().out


def test_main_aponta_redirect_ausente_pagina_sem_redirect_e_destino_inexistente(
    check_redirects, tmp_path, monkeypatch, capsys
):
    mapa = {"sumiu.md": "novo.md", "parada.md": "novo.md", "ok.md": "faltando/index.md"}
    monkeypatch.setattr(check_redirects, "carrega_hook", lambda: hook_falso(mapa))
    pagina(tmp_path, "parada", "<html>sem script</html>")
    pagina(tmp_path, "ok", REDIRECT)
    pagina(tmp_path, "novo")
    assert check_redirects.main(str(tmp_path)) == 1
    saida = capsys.readouterr().out
    assert "sem redirect gerado: sumiu.md" in saida
    assert "página antiga não redireciona: parada.md" in saida
    assert "destino inexistente: ok.md -> faltando/index.md" in saida
