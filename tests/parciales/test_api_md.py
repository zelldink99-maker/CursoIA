from scripts.documentacion import generar_api_md as g


def test_curl_de_un_get():
    ejemplo = {"metodo": "GET", "ruta": "/salud"}
    assert g.curl(ejemplo) == "curl -s http://127.0.0.1:8000/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    ejemplo = {"metodo": "POST", "ruta": "/consultas", "json": {"a": "é"}}
    orden = g.curl(ejemplo)
    assert "-X POST" in orden
    assert "Content-Type: application/json" in orden
    assert "'{\"a\": \"é\"}'" in orden


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 3, "maxLength": 500}) == "3 a 500 caracteres"
    assert g.regla({"pattern": r"^PED-\d{4}$"}) == r"formato `^PED-\d{4}$`"
    assert g.regla({}) == "sin restricción"


def test_las_rutas_se_asocian_a_la_plantilla_del_contrato():
    rutas = ["/reportes/{periodo}", "/reportes/actual"]
    assert g.ruta_de("/reportes/2026-11", rutas) == "/reportes/{periodo}"
    assert g.ruta_de("/reportes/actual", rutas) == "/reportes/actual"


def test_comprobar_detecta_un_documento_viejo(tmp_path, monkeypatch):
    viejo = tmp_path / "api.md"
    viejo.write_text("# otra cosa", encoding="utf-8")
    monkeypatch.setattr(g, "SALIDA", viejo)
    assert g.main(["--comprobar"]) == 1
    assert viejo.read_text(encoding="utf-8") == "# otra cosa"


def test_comprobar_acepta_el_documento_nuevo(tmp_path, monkeypatch):
    nuevo = tmp_path / "api.md"
    monkeypatch.setattr(g, "SALIDA", nuevo)
    assert g.main([]) == 0
    assert g.main(["--comprobar"]) == 0
    documento = nuevo.read_text(encoding="utf-8")
    assert documento.count("#### E-") == 9
    assert documento.count("'@ | python -") == 9
    for estado in (200, 404, 405, 422, 500, 503):
        assert f"Respuesta HTTP **{estado}**" in documento


def test_todas_las_operaciones_publicas_tienen_ejemplos():
    assert g.sin_ejemplos(g.app.openapi()) == []


def test_una_operacion_sin_ejemplos_se_nombra(monkeypatch, capsys):
    spec = g.app.openapi()
    ampliado = {**spec, "paths": {**spec["paths"], "/version": {"get": {}}}}
    monkeypatch.setattr(g.app, "openapi", lambda: ampliado)
    assert g.main([]) == 1
    assert "sin ejemplos: GET /version" in capsys.readouterr().out
