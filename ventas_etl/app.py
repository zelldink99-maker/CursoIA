import asyncio
import hashlib
import json
import logging
import os
import re
import secrets
from calendar import monthrange
from collections import Counter

from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from analytics import Filters, export_pdf, export_xlsx, monthly_comparison, sales_filter, summary
from ayuda import MANUAL, resolver_ayuda
from db import PASSWORDS, connect, migrate
from etl import MAX_BYTES, headings, sheets, validate
from generative import explain, explain_structured, provider_enabled
from logica import _extraer_periodo
from seguridad import detectar_inyeccion, limpiar_salida, normalizar

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("VENTAS_DATA", str(ROOT / "local_data")))
ZONE = ZoneInfo("America/Santiago")
COOKIE = "ventas_session"
PREFIX = "/api/v1"
EDITOR = ("administrador", "operador")
LOGGER = logging.getLogger("uvicorn.error").getChild("ventas_etl")
ATTEMPTS = {}
ATTEMPTS_LOCK = Lock()


def next_time(now, frequency):
    local = now.astimezone(ZONE).replace(hour=9, minute=0, second=0, microsecond=0)
    if frequency == "diaria":
        return local + timedelta(days=1)
    if frequency == "semanal":
        return local + timedelta(days=7)
    month = local.month % 12 + 1
    year = local.year + (month == 1)
    return local.replace(year=year, month=month, day=min(local.day, monthrange(year, month)[1]))


def scheduler_tick():
    with connect() as db:
        due = db.execute(
            """SELECT s.*, r.accepted, r.sheet, r.mapping, u.id AS upload_id, u.digest, u.suffix
               FROM schedules s JOIN runs r ON r.id=s.run JOIN uploads u ON u.id=r.upload
               WHERE s.active AND s.next_run <= now() ORDER BY s.next_run
               LIMIT 20 FOR UPDATE OF s SKIP LOCKED"""
        ).fetchall()
        for row in due:
            now = datetime.now(timezone.utc)
            path = DATA / str(row["upload_id"])
            try:
                with path.open("rb") as source:
                    checksum = hashlib.file_digest(source, "sha256").hexdigest()
                if checksum != row["digest"]:
                    raise ValueError("El archivo aprobado cambió.")
                accepted, rejected = validate(get_sheet({"id": row["upload_id"], "suffix": row["suffix"]},
                                                        row["sheet"]), row["mapping"])
                status = f"Revalidada: {len(accepted)} válidas, {len(rejected)} rechazadas. Carga ya publicada."
            except (HTTPException, ValueError, OSError):
                status = "No se pudo revalidar el archivo aprobado."
            db.execute(
                """UPDATE schedules SET last_run=%s,last_result=%s,next_run=%s WHERE id=%s""",
                (now, status, next_time(now, row["frequency"]), row["id"]),
            )
            db.execute(
                "INSERT INTO schedule_history(schedule,executed,result) VALUES (%s,%s,%s)",
                (row["id"], now, status),
            )
            db.execute("INSERT INTO audit(org,actor,action) VALUES (%s,%s,%s)",
                       (row["org"], row["actor"], "revalidación programada"))


async def scheduler():
    while True:
        try:
            await run_in_threadpool(scheduler_tick)
        except Exception:
            LOGGER.exception("Falló la revisión de programaciones.")
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(application):
    await run_in_threadpool(migrate)
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    task = asyncio.create_task(scheduler())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(title="VentasETL AI", lifespan=lifespan, docs_url=None, redoc_url=None)


def error_api(request, estado, codigo, mensaje, campos=None, headers=None):
    body = {"codigo": codigo, "mensaje": mensaje, "detail": mensaje,
            "trace_id": getattr(request.state, "trace_id", None)}
    if campos is not None:
        body["campos"] = campos
    return JSONResponse(body, status_code=estado, headers=headers)


@app.exception_handler(RequestValidationError)
async def entrada_invalida(request, exc):
    campos = [{"campo": ".".join(str(parte) for parte in error["loc"]), "problema": error["msg"]}
              for error in exc.errors()]
    return error_api(request, 422, "entrada_invalida", "Revisa los campos del formulario.", campos)


@app.exception_handler(StarletteHTTPException)
async def fallo_http(request, exc):
    return error_api(request, exc.status_code, f"http_{exc.status_code}", exc.detail, headers=exc.headers)


@app.middleware("http")
async def headers(request, call_next):
    es_api = request.url.path.startswith(PREFIX + "/")
    inicio = monotonic()
    if es_api:
        request.state.trace_id = uuid4().hex
    length = request.headers.get("content-length", "")
    if request.url.path == PREFIX + "/uploads" and request.method == "POST" and (
        not length.isdecimal() or len(length) > 9 or int(length) > MAX_BYTES + 65536
    ):
        response = error_api(request, 413, "carga_invalida", "La carga excede el límite o no declara su tamaño.")
    else:
        response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
        "form-action 'self'; style-src 'self'; img-src 'self' data:"
    )
    if es_api:
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Trace-Id"] = request.state.trace_id
        LOGGER.info(json.dumps({"evento": "peticion_etl", "trace_id": request.state.trace_id,
                                "ruta": getattr(request.scope.get("route"), "path", None),
                                "metodo": request.method, "estado": response.status_code,
                                "modo": getattr(request.state, "modo", None),
                                "ms": round((monotonic() - inicio) * 1000)}))
    return response


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def actor(request: Request):
    raw = request.cookies.get(COOKIE, "")
    with connect() as db:
        user = db.execute(
            """SELECT u.id,u.org,u.email,u.role,s.csrf FROM sessions s JOIN users u
               ON u.id=s.account WHERE s.token=%s AND s.expires>now()""", (digest(raw),)
        ).fetchone()
    if not user:
        raise HTTPException(401, "Inicia sesión.")
    if request.method in ("POST", "PATCH", "DELETE") and not secrets.compare_digest(
        request.headers.get("X-CSRF-Token", ""), user["csrf"]
    ):
        raise HTTPException(403, "Sesión de formulario inválida.")
    return user


def editor(user=Depends(actor)):
    if user["role"] not in EDITOR:
        raise HTTPException(403, "La operación requiere un operador o administrador.")
    return user


def admin(user=Depends(actor)):
    if user["role"] != "administrador":
        raise HTTPException(403, "La operación requiere un administrador.")
    return user


def audit(db, user, action):
    db.execute("INSERT INTO audit(org,actor,action) VALUES (%s,%s,%s)",
               (user["org"], user["id"], action))


class Credentials(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class NewUser(Credentials):
    role: Literal["administrador", "operador", "analista"]
    password: str = Field(min_length=12, max_length=128)


class Load(BaseModel):
    upload: UUID
    hoja: str = Field(min_length=1, max_length=120)
    mapeo: dict[str, str] = Field(default_factory=dict, max_length=10)


class Schedule(BaseModel):
    run: UUID
    frequency: Literal["diaria", "semanal", "mensual"]
    active: bool = True


class Question(BaseModel):
    pregunta: str = Field(min_length=1, max_length=600)
    filtros: Filters = Field(default_factory=Filters)
    continuacion: bool = False
    usar_periodo_de_pregunta: bool = False
    comparar_meses: tuple[date, date] | None = None


class DetailFilters(Filters):
    page: int = Field(default=1, ge=1, le=500)


class Comparison(BaseModel):
    actual: date
    anterior: date
    region: str = Field(default="", max_length=120)
    categoria: str = Field(default="", max_length=120)


def editorial(intent, evidence, local, request):
    response, mode = explain_structured(intent, evidence) if evidence else (None, "simulado")
    request.state.modo = mode
    texto = response.model_dump() if response else local
    return {
        "resumen": limpiar_salida(texto["resumen"]),
        "hallazgos": [limpiar_salida(line) for line in texto["hallazgos"]],
        "sugerencias": [limpiar_salida(line) for line in texto["sugerencias"]],
        "modo": mode, "trace_id": request.state.trace_id,
    }


@app.get(PREFIX + "/salud")
def health():
    with connect() as db:
        db.execute("SELECT 1")
    return {"estado": "ok", "modo_ia": "gemini" if provider_enabled() else "simulado"}


@app.post(PREFIX + "/auth/login")
def login(body: Credentials, request: Request, response: Response):
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Origen inválido.")
    email = body.email.strip().lower()
    address = request.client.host if request.client else "local"
    now = monotonic()
    with ATTEMPTS_LOCK:
        for key in list(ATTEMPTS):
            if ATTEMPTS[key][0] <= now:
                del ATTEMPTS[key]
        expiry, count = ATTEMPTS.get(address, (now + 60, 0))
        if count >= 12:
            raise HTTPException(429, "Espera un minuto y vuelve a intentar.")
        ATTEMPTS[address] = (expiry, count + 1)
    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE email=%s", (email,)).fetchone()
        try:
            if not user or not PASSWORDS.verify(user["password"], body.password):
                raise VerifyMismatchError
        except VerifyMismatchError:
            raise HTTPException(401, "Credenciales inválidas.") from None
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires<=now()")
        db.execute("INSERT INTO sessions VALUES (%s,%s,%s,now()+interval '8 hours')",
                   (digest(token), user["id"], csrf))
        audit(db, user, "inicio de sesión")
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=28800,
                        secure=os.environ.get("VENTAS_SECURE_COOKIE") == "1")
    return {"email": user["email"], "role": user["role"], "csrf": csrf}


@app.get(PREFIX + "/auth/me")
def me(user=Depends(actor)):
    return {key: user[key] for key in ("email", "role", "csrf")}


@app.post(PREFIX + "/auth/logout")
def logout(request: Request, response: Response, user=Depends(actor)):
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE token=%s", (digest(request.cookies[COOKIE]),))
        audit(db, user, "cierre de sesión")
    response.delete_cookie(COOKIE)
    return {"estado": "ok"}


@app.get(PREFIX + "/users")
def users(user=Depends(admin)):
    with connect() as db:
        return db.execute("SELECT email,role FROM users WHERE org=%s ORDER BY email",
                          (user["org"],)).fetchall()


@app.get(PREFIX + "/audit")
def audit_events(user=Depends(admin)):
    with connect() as db:
        return db.execute(
            """SELECT a.id,a.created,a.action,u.email FROM audit a JOIN users u ON u.id=a.actor
               WHERE a.org=%s ORDER BY a.created DESC,a.id DESC LIMIT 30""", (user["org"],)
        ).fetchall()


@app.post(PREFIX + "/users")
def add_user(body: NewUser, user=Depends(admin)):
    email = body.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(422, "Ingresa un correo válido.")
    with connect() as db:
        created = db.execute(
            "INSERT INTO users VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
            (uuid4(), user["org"], email, PASSWORDS.hash(body.password), body.role),
        ).fetchone()
        if not created:
            raise HTTPException(409, "El correo ya existe.")
        audit(db, user, "creación de usuario")
    return {"estado": "ok"}


def read_excel(path, suffix):
    try:
        return sheets(path, suffix)
    except Exception as error:
        if isinstance(error, (MemoryError, OSError)) and not isinstance(error, FileNotFoundError):
            LOGGER.warning("Error de lectura de Excel: %s", type(error).__name__)
        raise HTTPException(422, "Excel inválido, restringido o fuera de los límites.") from None


@app.post(PREFIX + "/uploads")
def upload(file: Annotated[UploadFile, File()], user=Depends(editor)):
    filename = (file.filename or "").replace("\\", "/").split("/")[-1][:160]
    suffix = Path(filename).suffix.lower()
    if suffix not in (".xls", ".xlsx"):
        raise HTTPException(422, "Selecciona un archivo .xlsx o .xls.")
    content = file.file.read(MAX_BYTES + 1)
    if not content or len(content) > MAX_BYTES:
        raise HTTPException(413, "El archivo debe pesar hasta 20 MB.")
    checksum = hashlib.sha256(content).hexdigest()
    identity = uuid4()
    path = DATA / str(identity)
    path.write_bytes(content)
    save = False
    try:
        book = read_excel(path, suffix)
        if not book:
            raise HTTPException(422, "El archivo no contiene hojas.")
        with connect() as db:
            added = db.execute(
                """INSERT INTO uploads(id,org,digest,filename,suffix) VALUES (%s,%s,%s,%s,%s)
                   ON CONFLICT(org,digest) DO NOTHING RETURNING id""",
                (identity, user["org"], checksum, filename, suffix),
            ).fetchone()
            if not added:
                identity = db.execute("SELECT id FROM uploads WHERE org=%s AND digest=%s",
                                      (user["org"], checksum)).fetchone()["id"]
            audit(db, user, "carga de Excel")
        save = bool(added)
        return {"id": identity, "hojas": list(book), "nombre": filename, "bytes": len(content)}
    finally:
        if not save:
            path.unlink(missing_ok=True)


def get_upload(db, org, identity):
    entry = db.execute("SELECT * FROM uploads WHERE org=%s AND id=%s", (org, identity)).fetchone()
    if not entry:
        raise HTTPException(404, "Carga no encontrada.")
    return entry


def get_sheet(entry, title):
    book = read_excel(DATA / str(entry["id"]), entry["suffix"])
    if title not in book:
        raise HTTPException(422, "Selecciona una hoja válida.")
    return book[title]


@app.get(PREFIX + "/uploads/{identity}/preview")
def preview(identity: UUID, hoja: str, pagina: int = 1, user=Depends(editor)):
    if pagina < 1 or pagina > 5000:
        raise HTTPException(422, "Página fuera de rango.")
    with connect() as db:
        entry = get_upload(db, user["org"], identity)
    rows = get_sheet(entry, hoja)
    start = 1 + (pagina - 1) * 20
    return {"columnas": headings(rows), "filas": rows[start:start+20], "total": max(len(rows)-1, 0)}


def load_rows(db, body, user):
    entry = get_upload(db, user["org"], body.upload)
    rows = get_sheet(entry, body.hoja)
    try:
        return validate(rows, body.mapeo)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


@app.post(PREFIX + "/etl/validate")
def validate_load(body: Load, user=Depends(editor)):
    accepted, errors = validation_statistics(body, user)
    return {"aceptadas": accepted, "rechazadas": len(errors), "errores": errors[:100]}


def validation_statistics(body, user):
    with connect() as db:
        rows, rejected = load_rows(db, body, user)
        known = existing_sales(db, user["org"], rows)
    return len(rows) - len(known), rejected + known


@app.post(PREFIX + "/ai/load-review")
def ai_load_review(body: Load, request: Request, user=Depends(editor)):
    accepted, errors = validation_statistics(body, user)
    reasons = Counter(row["motivo"] for row in errors)
    local = {"resumen": "Prioriza las causas que afectan más filas antes de publicar." if reasons else
             "La validación no detectó rechazos.", "hallazgos": [],
             "sugerencias": ["Corrige las causas más frecuentes en el Excel y vuelve a validar."] if reasons else []}
    evidence = {"aceptadas": accepted, "rechazadas": len(errors), "motivos": reasons.most_common(8)} if reasons else {}
    return {**editorial("Ordena la revisión de los rechazos y explica qué corregir", evidence, local, request),
            "aceptadas": accepted, "rechazadas": len(errors), "motivos": reasons.most_common(8)}


def existing_sales(db, org, rows):
    if not rows:
        return []
    keys = db.execute(
        """SELECT DISTINCT k.sale,k.line FROM unnest(%s::text[],%s::text[]) AS k(sale,line)
           JOIN sales s ON s.sale=k.sale AND (s.line=k.line OR s.line='' OR k.line='')
           WHERE s.org=%s""",
        ([row[0] for row in rows], [row[1] for row in rows], org),
    ).fetchall()
    existing = {(row["sale"], row["line"]) for row in keys}
    return [{"fila": row[-1], "motivo": "Clave de venta ya publicada."}
            for row in rows if row[:2] in existing]


@app.post(PREFIX + "/etl/runs")
def publish(body: Load, user=Depends(editor)):
    fingerprint = digest(json.dumps(body.model_dump(mode="json"), sort_keys=True))
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (str(user["org"]),))
        existing = db.execute("SELECT * FROM runs WHERE org=%s AND fingerprint=%s",
                              (user["org"], fingerprint)).fetchone()
        if existing:
            return run_response(existing, True)
        rows, rejected = load_rows(db, body, user)
        duplicates = existing_sales(db, user["org"], rows)
        excluded = {item["fila"] for item in duplicates}
        rows = [row for row in rows if row[-1] not in excluded]
        rejected += duplicates
        identity = uuid4()
        saved = db.execute(
            """INSERT INTO runs(id,org,upload,actor,fingerprint,sheet,mapping,accepted,rejected)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (identity, user["org"], body.upload, user["id"], fingerprint,
             body.hoja, Jsonb(body.mapeo), len(rows), Jsonb(rejected)),
        ).fetchone()
        if rows:
            with db.cursor() as cursor:
                cursor.executemany(
                    """INSERT INTO sales(org,run,sale,line,day,product,category,region,quantity,net)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    [(user["org"], identity, *row[:-1]) for row in rows],
                )
        audit(db, user, "publicación de ventas")
        return run_response(saved)


def run_response(row, reused=False):
    return {"id": row["id"], "hoja": row["sheet"], "fecha": row["created"],
            "aceptadas": row["accepted"], "rechazadas": len(row["rejected"]),
            "reutilizada": reused}


@app.get(PREFIX + "/etl/runs")
def runs(user=Depends(actor)):
    with connect() as db:
        return [run_response(row) for row in db.execute(
            "SELECT * FROM runs WHERE org=%s ORDER BY created DESC LIMIT 50", (user["org"],)
        ).fetchall()]


@app.get(PREFIX + "/etl/runs/{identity}/errores")
def run_errors(identity: UUID, user=Depends(editor)):
    with connect() as db:
        row = db.execute("SELECT rejected FROM runs WHERE id=%s AND org=%s",
                         (identity, user["org"])).fetchone()
    if row is None:
        raise HTTPException(404, "Ejecución no encontrada.")
    return Response(json.dumps(row["rejected"], ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="errores-etl.json"'})


@app.get(PREFIX + "/analytics/summary")
def metrics(filters: Annotated[Filters, Query()], user=Depends(actor)):
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        result = summary(db, user["org"], filters)
        latest = db.execute("SELECT id,created FROM runs WHERE org=%s ORDER BY created DESC LIMIT 1",
                            (user["org"],)).fetchone()
    return {**result, "ultima_ejecucion": latest}


def report_rows(db, user, filters, limit, offset=0):
    where, args = sales_filter(user["org"], filters)
    return db.execute(
        f"""SELECT sale,line,day,product,category,region,quantity,net FROM sales
            WHERE {where} ORDER BY day,sale,line LIMIT %s OFFSET %s""",
        [*args, limit, offset],
    ).fetchall()


@app.get(PREFIX + "/reports/detail")
def detail(filters: Annotated[DetailFilters, Query()], user=Depends(actor)):
    with connect() as db:
        return report_rows(db, user, filters, 20, (filters.page - 1) * 20)


@app.get(PREFIX + "/reports/{kind}")
def report(kind: Literal["xlsx", "pdf"], filters: Annotated[Filters, Query()], user=Depends(actor)):
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        result = summary(db, user["org"], filters)
        if kind == "xlsx":
            rows = report_rows(db, user, filters, 10001)
            if len(rows) > 10000:
                raise HTTPException(422, "Acota los filtros para exportar hasta 10.000 filas.")
            content = export_xlsx(result, rows)
        else:
            content = export_pdf(result)
        audit(db, user, "exportación " + kind)
    media = "application/pdf" if kind == "pdf" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(content, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="ventas.{kind}"'})


@app.post(PREFIX + "/ai/insights")
def insights(filters: Filters, user=Depends(actor)):
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        result = summary(db, user["org"], filters)
    months = result["meses"]
    delta = None
    if len(months) >= 2 and months[-2]["ventas"]:
        delta = round((months[-1]["ventas"] - months[-2]["ventas"]) * 100 / months[-2]["ventas"], 1)
    leader = max(result["categorias"], key=lambda row: row["ventas"], default=None)
    narrative, mode = explain("Resumen de ventas", {
        "ordenes": result["ordenes"], "ventas_clp": result["ventas"],
        "variacion": delta,
        "meses": [{"periodo": row["grupo"], "ventas_clp": int(row["ventas"])} for row in months[-2:]],
    })
    return {"periodo": [result["desde"], result["hasta"]], "fuentes": result["fuentes"],
            "variacion": delta, "categoria": leader, "ultimos_periodos": months[-2:],
            "ventas": result["ventas"], "ordenes": result["ordenes"],
            "explicacion": limpiar_salida(narrative), "modo": mode}


def compare(body, org):
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        return monthly_comparison(db, org, body.actual, body.anterior, body.region, body.categoria)


@app.get(PREFIX + "/analytics/comparison")
def comparison(body: Annotated[Comparison, Query()], user=Depends(actor)):
    return compare(body, user["org"])


@app.post(PREFIX + "/ai/comparison")
def ai_comparison(body: Comparison, request: Request, user=Depends(actor)):
    data = compare(body, user["org"])
    return {**explain_comparison(data, request), "comparacion": data}


def explain_comparison(data, request):
    totals = {period: {k: data[period][k] for k in ("ventas", "ordenes", "ticket")}
              for period in ("actual", "anterior")}
    delta = totals["actual"]["ventas"] - totals["anterior"]["ventas"]
    local = {"resumen": ("Las ventas aumentaron." if delta > 0 else "Las ventas bajaron." if delta < 0 else
                         "Las ventas se mantuvieron al comparar los períodos."), "hallazgos": [],
             "sugerencias": ["Revisa en el ranking qué grupos aportaron más al cambio."]}
    if not totals["anterior"]["ordenes"]:
        local["resumen"] = "El mes de comparación no tiene órdenes registradas con estos filtros."
    evidence = {**totals, "aportes_regionales_en_orden": [r["cambio"] for r in data["regiones"][:6]]}
    if not any(p["ordenes"] for p in totals.values()):
        evidence = {}
    return editorial("Explica la variación de ventas entre los dos períodos observados", evidence, local, request)


@app.post(PREFIX + "/ai/executive-report")
def ai_executive_report(filters: Filters, request: Request, user=Depends(actor)):
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        data = summary(db, user["org"], filters)
    metrics = {k: data[k] for k in ("ventas", "ordenes", "ticket", "crecimiento")}
    local = {"resumen": "Resumen de las ventas registradas para el período seleccionado." if data["ordenes"] else
             "No hay órdenes registradas para estos filtros.", "hallazgos": [],
             "sugerencias": ["Revisa el detalle para contrastar los importes por región."] if data["ordenes"] else []}
    evidence = {**metrics, "serie_mensual": [{"mes": r["grupo"], "ventas": int(r["ventas"])} for r in data["meses"][-12:]]}
    return {**editorial("Redacta un informe ejecutivo breve de las ventas observadas", evidence if data["ordenes"] else {},
                        local, request), "metricas": metrics, "fuentes": data["fuentes"], "filtros": filters,
            "desde": data["desde"], "hasta": data["hasta"]}


@app.get(PREFIX + "/ai/status")
def ai_status(requerir_gemini: bool = False, user=Depends(actor)):
    habilitado = provider_enabled()
    if requerir_gemini and not habilitado:
        raise HTTPException(503, "Gemini no está configurado para esta instancia.")
    return {"modo": "gemini" if habilitado else "simulado"}


@app.get(PREFIX + "/help/manual")
def help_manual(user=Depends(actor)):
    return FileResponse(MANUAL, media_type="text/plain")


@app.get(PREFIX + "/chat/sessions")
def chats(user=Depends(actor)):
    with connect() as db:
        return db.execute("SELECT * FROM chats WHERE owner=%s ORDER BY created DESC LIMIT 30",
                          (user["id"],)).fetchall()


@app.post(PREFIX + "/chat/sessions")
def chat(body: Question, request: Request, user=Depends(actor)):
    question = body.pregunta.strip()
    if not question:
        raise HTTPException(422, "Escribe una pregunta.")
    if detectar_inyeccion(question):
        request.state.modo = "rechazada"
        raise HTTPException(400, "La consulta no cumple las reglas de uso del asistente.")
    if question.casefold().startswith("ayuda:"):
        answer = {"ventas": None, "ordenes": None, "ticket": None, "desglose": [], "fuentes": [],
                  **resolver_ayuda(question.partition(":")[2].strip())}
    elif body.comparar_meses or re.search(r"\b(?:compara\w*|variacion)\b", normalizar(question)):
        answer = chat_comparison(question, body.filtros, user["org"], request, body.comparar_meses)
    else:
        answer = responder_ventas(question, body.filtros, user["org"], request, body.continuacion, body.usar_periodo_de_pregunta)
    request.state.modo = answer["modo"]
    answer["trace_id"] = request.state.trace_id
    with connect() as db:
        return db.execute(
            "INSERT INTO chats VALUES (%s,%s,%s,%s) RETURNING *",
            (uuid4(), user["id"], question, Jsonb(jsonable_encoder(answer))),
        ).fetchone()


def chat_comparison(question, filters, org, request, periods=None):
    partes = re.split(r"\s+(?:con|vs\.?|frente a|respecto (?:a|de))\s+", question, maxsplit=1, flags=re.I)
    months = [_extraer_periodo(parte) for parte in partes]
    actual = periods[0] if periods else date.fromisoformat(months[0] + "-01") if months[0] else (filters.desde or filters.hasta)
    if not actual:
        where, args = sales_filter(org, filters)
        with connect() as db:
            actual = db.execute(f"SELECT max(day) AS fecha FROM sales WHERE {where}", args).fetchone()["fecha"]
    actual = (actual or datetime.now(ZONE).date()).replace(day=1)
    base = periods[1] if periods else date.fromisoformat(months[1] + "-01") if len(months) > 1 and months[1] else (
        (actual - timedelta(days=1)).replace(day=1) if actual > date.min else actual
    )
    data = compare(Comparison(actual=actual, anterior=base, region=filters.region, categoria=filters.categoria), org)
    values = data["actual"]
    output = explain_comparison(data, request)
    return {**{key: values[key] for key in ("ventas", "ordenes", "ticket", "fuentes", "filtros")},
            **output, "mensaje": output["resumen"], "desglose": [], "comparacion": data}


def responder_ventas(question, filters, org, request, continuacion=False, usar_periodo_de_pregunta=False):
    month = _extraer_periodo(question)
    if month and (usar_periodo_de_pregunta or not (filters.desde or filters.hasta)):
        first = date.fromisoformat(month + "-01")
        filters = filters.model_copy(update={
            "desde": first,
            "hasta": first.replace(day=monthrange(first.year, first.month)[1]),
        })
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        result = summary(db, org, filters)
        normalized = normalizar(question)
        dimension = ("regiones" if "region" in normalized else
                     "categorias" if "categor" in normalized else
                     "productos" if "producto" in normalized else None)
        known = continuacion or any(term in normalized for term in
                    ("venta", "vend", "ticket", "orden", "pedido", "factur", "region", "categor", "producto"))
        group_rows = sorted(result[dimension], key=lambda row: (-row["ventas"], row["grupo"])) if known and dimension else []
        answer = jsonable_encoder({
            "modo": "simulado", "filtros": filters, "desde": result["desde"], "hasta": result["hasta"],
            "fuentes": result["fuentes"] if known else [],
            "ventas": result["ventas"] if known else None,
            "ordenes": result["ordenes"] if known else None,
            "ticket": result["ticket"] if known else None,
            "desglose": group_rows,
            "mensaje": ("Consulta de ventas basada en los filtros seleccionados." if result["ordenes"]
                        else "No hay ventas para los filtros seleccionados.") if known else
                       "Puedo consultar ventas, órdenes y desgloses con los filtros seleccionados.",
        })
    if known and result["ordenes"]:
        if group_rows:
            leader = group_rows[0]
            answer["mensaje"] = f"{leader['grupo']} encabeza el desglose de ventas para los filtros seleccionados."
        elif "ticket" in normalized:
            answer["mensaje"] = "El ticket promedio se calcula dividiendo las ventas netas por las órdenes del período."
        response = editorial(f"Explica el ranking de ventas por {dimension}" if dimension else "Resume las ventas observadas", {
            "ordenes": result["ordenes"], "ventas_clp": result["ventas"],
            "ticket_clp": result["ticket"],
            "montos_por_grupo_clp": [int(row["ventas"]) for row in answer["desglose"][:12]],
        }, {"resumen": answer["mensaje"], "hallazgos": [], "sugerencias": []}, request)
        answer.update(response, mensaje=response["resumen"])
    return answer


@app.delete(PREFIX + "/chat/sessions/{identity}")
def delete_chat(identity: UUID, user=Depends(actor)):
    with connect() as db:
        db.execute("DELETE FROM chats WHERE id=%s AND owner=%s", (identity, user["id"]))
    return {"estado": "ok"}


@app.get(PREFIX + "/schedules")
def schedules(user=Depends(editor)):
    with connect() as db:
        return db.execute(
            """SELECT s.*, COALESCE(h.historial,'[]'::jsonb) AS historial
               FROM schedules s LEFT JOIN LATERAL (
                   SELECT jsonb_agg(to_jsonb(e) ORDER BY e.executed DESC) AS historial
                   FROM (SELECT executed,result FROM schedule_history WHERE schedule=s.id
                         ORDER BY executed DESC LIMIT 5) e
               ) h ON true WHERE s.org=%s ORDER BY s.next_run LIMIT 100""",
            (user["org"],),
        ).fetchall()


@app.post(PREFIX + "/schedules")
@app.patch(PREFIX + "/schedules/{identity}")
def save_schedule(body: Schedule, identity: UUID | None = None, user=Depends(editor)):
    due = next_time(datetime.now(timezone.utc), body.frequency)
    with connect() as db:
        if not db.execute("SELECT 1 FROM runs WHERE id=%s AND org=%s AND accepted>0",
                          (body.run, user["org"])).fetchone():
            raise HTTPException(404, "Selecciona una ejecución publicada.")
        if identity:
            row = db.execute(
                """UPDATE schedules SET run=%s,frequency=%s,active=%s,next_run=%s,actor=%s
                   WHERE id=%s AND org=%s RETURNING id""",
                (body.run, body.frequency, body.active, due, user["id"], identity, user["org"]),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Programación no encontrada.")
        else:
            identity = uuid4()
            db.execute(
                """INSERT INTO schedules(id,org,run,actor,frequency,active,next_run)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                (identity, user["org"], body.run, user["id"], body.frequency, body.active, due),
            )
        audit(db, user, "guardado de programación")
    return {"id": identity}


@app.delete(PREFIX + "/schedules/{identity}")
def delete_schedule(identity: UUID, user=Depends(editor)):
    with connect() as db:
        db.execute("DELETE FROM schedules WHERE id=%s AND org=%s", (identity, user["org"]))
        audit(db, user, "eliminación de programación")
    return {"estado": "ok"}


static = ROOT / "static"
if static.is_dir():
    app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")

    @app.get("/")
    @app.get("/etl")
    @app.get("/analisis")
    @app.get("/chat")
    @app.get("/reportes")
    @app.get("/programaciones")
    @app.get("/configuracion")
    def frontend():
        return FileResponse(static / "index.html")


