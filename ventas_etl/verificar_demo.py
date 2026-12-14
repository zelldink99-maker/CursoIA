"""Verifica la demo local y deja publicada la muestra válida."""

import json
import mimetypes
import os
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

ROOT = Path(__file__).parent
BASE = os.getenv("VENTAS_DEMO_URL", "http://127.0.0.1:8090")
PREFIX = "/api/v1"


class Client:
    def __init__(self, base=BASE, timeout=30):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        self.csrf = ""
        self.base = base.rstrip("/")
        self.timeout = timeout

    def request(self, path, method="GET", data=None, headers=None, code=200, raw=False):
        request_headers = dict(headers or {})
        if self.csrf:
            request_headers["X-CSRF-Token"] = self.csrf
        if isinstance(data, dict):
            data = json.dumps(data).encode()
            request_headers["Content-Type"] = "application/json"
        request = Request(self.base + path, data=data, headers=request_headers, method=method)
        try:
            response = self.opener.open(request, timeout=self.timeout)
        except HTTPError as error:
            response = error
        with response:
            body = response.read()
            assert response.status == code, (path, response.status, body[:400])
            return body if raw else json.loads(body)

    def upload(self, filename, code=200):
        content = (ROOT / "fixtures" / filename).read_bytes()
        boundary = uuid4().hex
        media = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        header = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"{filename}\"\r\nContent-Type: {media}\r\n\r\n"
        )
        body = header.encode() + content + f"\r\n--{boundary}--\r\n".encode()
        return self.request(PREFIX + "/uploads", "POST", body,
                            {"Content-Type": f"multipart/form-data; boundary={boundary}"}, code)


def verify(credentials):
    client = Client()
    client.request(PREFIX + "/analytics/summary", code=401)
    assert client.request(PREFIX + "/salud")["estado"] == "ok"
    for route in ("", "etl", "analisis", "chat", "reportes", "programaciones", "configuracion"):
        assert b'lang="es-CL"' in client.request("/" + route, raw=True)

    client.csrf = client.request(PREFIX + "/auth/login", "POST", credentials)["csrf"]
    csrf = client.csrf
    client.csrf = ""
    client.request(PREFIX + "/auth/logout", "POST", {}, code=403)
    client.csrf = csrf
    assert client.request(PREFIX + "/auth/me")["role"] == "administrador"
    client.upload("ventas_demo.csv", code=422)

    loaded = client.upload("ventas_demo.xlsx")
    assert client.upload("ventas_demo.xlsx")["id"] == loaded["id"]
    body = {"upload": loaded["id"], "hoja": "Ventas"}
    preview = client.request(PREFIX + f"/uploads/{loaded['id']}/preview?hoja=Ventas")
    assert preview["total"] == 12
    before = client.request(PREFIX + "/etl/validate", "POST", body)
    assert before["aceptadas"] in (0, 12)
    run = client.request(PREFIX + "/etl/runs", "POST", body)
    assert (run["aceptadas"], run["rechazadas"]) == (12, 0)
    repeated = client.request(PREFIX + "/etl/runs", "POST", body)
    assert repeated["id"] == run["id"] and repeated["reutilizada"]

    bad = client.upload("ventas_con_errores.xlsx")
    errors = client.request(PREFIX + "/etl/validate", "POST", {"upload": bad["id"], "hoja": "Ventas"})
    assert (errors["aceptadas"], errors["rechazadas"]) == (2, 4)
    review = client.request(PREFIX + "/ai/load-review", "POST", {"upload": bad["id"], "hoja": "Ventas"})
    assert (review["aceptadas"], review["rechazadas"]) == (2, 4)
    assert sum(amount for _, amount in review["motivos"]) == 4 and review["trace_id"]
    missing = client.upload("ventas_columnas_incompletas.xlsx")
    client.request(PREFIX + "/etl/runs", "POST",
                   {"upload": missing["id"], "hoja": "Ventas"}, code=422)
    both = client.upload("ventas_varias_hojas.xlsx")
    assert both["hojas"] == ["Ventas", "Alias"]
    alias = {"id_venta": "Pedido", "fecha": "Día", "id_producto": "Producto",
             "categoria": "Familia", "region": "Región", "cantidad": "Unidades",
             "precio_unitario_clp": "Precio CLP", "id_linea": "Línea",
             "descuento_clp": "Descuento CLP"}
    assert client.request(PREFIX + "/etl/validate", "POST", {
        "upload": both["id"], "hoja": "Alias", "mapeo": alias,
    })["aceptadas"] == 4

    summary = client.request(PREFIX + "/analytics/summary")
    assert (summary["ventas"], summary["ordenes"], summary["ticket"]) == (121000, 11, 11000), summary
    filters = "?desde=2026-11-01&hasta=2026-11-30"
    november = client.request(PREFIX + "/analytics/summary" + filters)
    assert (november["ventas"], november["ordenes"]) == (44000, 3)
    months = {"actual": "2026-11-01", "anterior": "2026-10-01"}
    compare = client.request(PREFIX + "/analytics/comparison?actual=2026-11-01&anterior=2026-10-01")
    assert compare["actual"]["ventas"] == sum(compare["actual"]["serie"]) == 44000
    assert len(compare["actual"]["serie"]) == 30 and len(compare["anterior"]["serie"]) == 31
    assert sum(row["cambio"] for row in compare["regiones"]) == 44000 - compare["anterior"]["ventas"]
    assert sum(row["ventas"] for row in compare["participacion_categorias"]) == 44000
    explanation = client.request(PREFIX + "/ai/comparison", "POST", months)
    assert explanation["comparacion"]["actual"]["ventas"] == 44000 and explanation["trace_id"]
    executive = client.request(PREFIX + "/ai/executive-report", "POST", {"desde": "2026-11-01", "hasta": "2026-11-30"})
    assert executive["metricas"]["ventas"] == 44000 and executive["resumen"] and executive["fuentes"]
    assert client.request(PREFIX + "/reports/pdf" + filters, raw=True).startswith(b"%PDF")
    assert client.request(PREFIX + "/reports/xlsx" + filters, raw=True).startswith(b"PK")
    detail = client.request(PREFIX + "/reports/detail" + filters)
    assert sum(int(row["net"]) for row in detail) == 44000
    client.request(PREFIX + "/analytics/summary?desde=2026-12-01&hasta=2026-11-01", code=422)
    insight = client.request(PREFIX + "/ai/insights", "POST", {})
    assert insight["ventas"] == 121000
    chat = client.request(PREFIX + "/chat/sessions", "POST",
                          {"pregunta": "¿Cuánto se vendió por región en noviembre de 2026?"})
    assert chat["answer"]["ventas"] == 44000
    client.request(PREFIX + f"/chat/sessions/{chat['id']}", "DELETE")
    followup = client.request(PREFIX + "/chat/sessions", "POST", {
        "pregunta": "¿Y solo en Metropolitana?", "continuacion": True,
        "filtros": {"region": "Metropolitana", "desde": "2026-11-01", "hasta": "2026-11-30"},
    })
    assert followup["answer"]["ventas"] == client.request(PREFIX + "/analytics/summary" + filters + "&region=Metropolitana")["ventas"]
    client.request(PREFIX + f"/chat/sessions/{followup['id']}", "DELETE")
    comparison_chat = client.request(PREFIX + "/chat/sessions", "POST", {
        "pregunta": "Compara noviembre de 2026 con octubre de 2026",
    })
    try:
        response = comparison_chat["answer"]
        assert response["ventas"] == 44000 and response["comparacion"]["anterior"]["filtros"]["desde"] == "2026-10-01"
        assert response["modo"] in {"gemini", "respaldo", "simulado"} and response["trace_id"]
    finally:
        client.request(PREFIX + f"/chat/sessions/{comparison_chat['id']}", "DELETE")
    comparison_followup = client.request(PREFIX + "/chat/sessions", "POST", {
        "pregunta": "¿Y solo en Metropolitana?", "continuacion": True, "filtros": {"region": "Metropolitana"},
        "comparar_meses": ["2026-11-01", "2026-10-01"],
    })
    try:
        scopes = comparison_followup["answer"]["comparacion"]
        assert scopes["actual"]["filtros"]["region"] == scopes["anterior"]["filtros"]["region"] == "Metropolitana"
        assert scopes["anterior"]["filtros"]["desde"] == "2026-10-01"
    finally:
        client.request(PREFIX + f"/chat/sessions/{comparison_followup['id']}", "DELETE")

    schedule = client.request(PREFIX + "/schedules", "POST",
                              {"run": run["id"], "frequency": "diaria"})
    schedule_path = PREFIX + f"/schedules/{schedule['id']}"
    try:
        assert any(row["id"] == schedule["id"] for row in client.request(PREFIX + "/schedules"))
        client.request(schedule_path, "PATCH", {"run": run["id"], "frequency": "semanal", "active": False})
        assert not next(row for row in client.request(PREFIX + "/schedules")
                        if row["id"] == schedule["id"])["active"]
    finally:
        client.request(schedule_path, "DELETE")
    events = client.request(PREFIX + "/audit")
    assert any(event["action"] == "exportación xlsx" for event in events)
    client.request(PREFIX + "/auth/logout", "POST")
    client.request(PREFIX + "/auth/me", code=401)
    print("Demo verificada: rutas, sesión, CSRF, cuatro Excel, idempotencia, comparación, acciones de IA, reportes, chat y programaciones.")


if __name__ == "__main__":
    access = ROOT / ".env.demo"
    verify(json.loads(access.read_text(encoding="utf-8-sig")))

