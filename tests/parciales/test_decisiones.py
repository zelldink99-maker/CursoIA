from scripts.documentacion import verificar_decisiones as v


def test_las_decisiones_se_leen_con_sus_campos():
    decisiones = v.leer_decisiones()
    assert v.decisiones_completas(decisiones)[0]
    assert decisiones["D-01"]["Estado"] == "vigente"


def test_una_decision_sin_costo_no_pasa():
    decisiones = v.leer_decisiones()
    decisiones["D-01"]["Costo"] = "Ninguno, según quien redactó esta decisión."
    ok, mensaje = v.costos_reales(decisiones)
    assert not ok and "D-01: Costo" in mensaje


def test_las_limitaciones_se_leen_de_la_tabla():
    filas = v.leer_limitaciones()
    assert filas["LIM-01"]["origen"] == "matriz_pruebas:MP-06"
    assert filas["LIM-02"]["riesgo"] == "R-09"


def test_toda_limitacion_declarada_esta_registrada():
    assert v.limitaciones_completas(v.leer_limitaciones())[0]


def test_una_limitacion_declarada_y_no_registrada_se_nombra():
    filas = v.leer_limitaciones()
    filas["LIM-02"]["origen"] = "transferencia:T-99"
    ok, mensaje = v.limitaciones_completas(filas)
    assert not ok
    assert "limitacion:idioma_sinonimos se declara y no se registra" in mensaje
    assert "transferencia:T-99 se registra y no se declara" in mensaje


def test_un_id_dentro_de_otra_palabra_no_cuenta_como_decision():
    assert v.ID_D.findall("X_D-01 D-011 D-01.") == ["D-01"]


def test_el_riesgo_debe_listar_los_origenes_de_la_limitacion(monkeypatch):
    filas = v.leer_limitaciones()
    lista = [
        {**riesgo, "limites": ["recuperacion_lexica"]} if riesgo["id"] == "R-09" else riesgo
        for riesgo in v.riesgos.RIESGOS
    ]
    monkeypatch.setattr(v.riesgos, "RIESGOS", lista)
    ok, mensaje = v.limitaciones_utiles(filas)
    assert not ok and "R-09 no lista idioma_sinonimos" in mensaje


def test_un_hallazgo_de_transferencia_debe_estar_en_su_fila(monkeypatch):
    monkeypatch.setattr(v.transferencia, "OBSERVACIONES", [{"id": "T-01", "causa": "producto", "ref": "LIM-02"}])
    filas = v.leer_limitaciones()
    assert not v.transferencia_registrada(filas)[0]
    filas["LIM-02"]["origen"] += ", transferencia:T-01"
    assert v.transferencia_registrada(filas)[0]
