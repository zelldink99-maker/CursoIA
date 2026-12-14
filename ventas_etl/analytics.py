from calendar import monthrange
from datetime import date
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from pydantic import BaseModel, Field, model_validator
from reportlab.pdfgen import canvas


class Filters(BaseModel):
    desde: date | None = None
    hasta: date | None = None
    region: str = Field(default="", max_length=120)
    categoria: str = Field(default="", max_length=120)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("La fecha inicial debe preceder a la final.")
        return self


def sales_filter(org, filters):
    conditions = ["org = %s"]
    args = [org]
    for value, condition in (
        (filters.desde, "day >= %s"), (filters.hasta, "day <= %s"),
        (filters.region, "region = %s"), (filters.categoria, "category = %s"),
    ):
        if value:
            conditions.append(condition)
            args.append(value)
    return " AND ".join(conditions), args


def summary(db, org, filters):
    where, args = sales_filter(org, filters)
    total = db.execute(
        f"""SELECT coalesce(sum(net),0) AS ventas, count(DISTINCT sale) AS ordenes,
            min(day) AS desde, max(day) AS hasta
            FROM sales WHERE {where}""", args
    ).fetchone()
    total["ventas"] = int(total["ventas"])
    total["ticket"] = round(Decimal(total["ventas"]) / total["ordenes"]) if total["ordenes"] else 0
    start, end = filters.desde or total["desde"], filters.hasta or total["hasta"]
    total["crecimiento"] = None
    if start and end and start.year > 1:
        def last_year(value):
            return value.replace(year=value.year - 1, day=28 if value.month == 2 and value.day == 29 else value.day)
        previous = filters.model_copy(update={"desde": last_year(start), "hasta": last_year(end)})
        prior_where, prior_args = sales_filter(org, previous)
        prior = db.execute(f"SELECT sum(net) AS net FROM sales WHERE {prior_where}", prior_args).fetchone()["net"]
        if prior:
            total["crecimiento"] = round((Decimal(total["ventas"]) - prior) * 100 / prior, 1)
    groups = {}
    for name, column in (
        ("meses", "to_char(day,'YYYY-MM')"), ("categorias", "category"),
        ("regiones", "region"), ("productos", "product"),
    ):
        groups[name] = db.execute(
            f"SELECT {column} AS grupo, sum(net) AS ventas FROM sales WHERE {where} "
            "GROUP BY 1 ORDER BY 1 LIMIT 200", args
        ).fetchall()
    sources = db.execute(
        f"SELECT DISTINCT run FROM sales WHERE {where} ORDER BY run LIMIT 100", args
    ).fetchall()
    return {**total, **groups, "fuentes": [row["run"] for row in sources]}


def month_filters(month, region, categoria):
    return Filters(desde=month.replace(day=1), hasta=month.replace(day=monthrange(month.year, month.month)[1]),
                   region=region, categoria=categoria)


def monthly_comparison(db, org, actual, anterior, region, categoria):
    filters = [month_filters(month, region, categoria) for month in (actual, anterior)]
    metrics = [summary(db, org, item) for item in filters]
    series = []
    for item in filters:
        where, args = sales_filter(org, item)
        rows = db.execute(f"SELECT day, sum(net) AS ventas FROM sales WHERE {where} GROUP BY day", args).fetchall()
        amounts = {row["day"].day: int(row["ventas"]) for row in rows}
        series.append([amounts.get(day, 0) for day in range(1, item.hasta.day + 1)])
    dimensions = {}
    category_share = []
    for key, column in (("regiones", "region"), ("categorias", "category")):
        grouped = []
        for item in filters:
            where, args = sales_filter(org, item)
            rows = db.execute(f"SELECT {column} AS nombre, sum(net) AS ventas FROM sales WHERE {where} GROUP BY 1", args).fetchall()
            grouped.append({row["nombre"]: int(row["ventas"]) for row in rows})
        a, b = grouped
        if key == "categorias":
            ordered = sorted(a.items(), key=lambda item: (-item[1], item[0]))
            category_share = [{"grupo": group, "ventas": amount} for group, amount in ordered[:5]]
            if len(ordered) > 5:
                category_share.append({"grupo": "Resto de categorías", "ventas": sum(v for _, v in ordered[5:])})
        ranking = [{"grupo": grupo, "actual": a.get(grupo, 0), "anterior": b.get(grupo, 0),
                    "cambio": a.get(grupo, 0) - b.get(grupo, 0)} for grupo in a.keys() | b.keys()]
        dimensions[key] = sorted(ranking, key=lambda row: (-abs(row["cambio"]), row["grupo"]))[:12]
    return {
        **{name: {"filtros": f, "serie": values, **{k: m[k] for k in ("ventas", "ordenes", "ticket", "fuentes")}}
           for name, f, values, m in zip(("actual", "anterior"), filters, series, metrics)},
        **dimensions, "participacion_categorias": category_share,
    }


def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export_xlsx(result, detail):
    book = Workbook()
    sheet = book.active
    sheet.title = "Resumen"
    sheet.append(["Ventas netas CLP", "Órdenes", "Ticket promedio CLP"])
    sheet.append([result["ventas"], result["ordenes"], result["ticket"]])
    for name in ("regiones", "productos"):
        sheet = book.create_sheet(name.capitalize())
        sheet.append(["Grupo", "Ventas netas CLP"])
        for item in result[name]:
            sheet.append([safe_cell(item["grupo"]), int(item["ventas"])])
    sheet = book.create_sheet("Detalle")
    sheet.append(["Orden", "Línea", "Fecha", "Producto", "Categoría", "Región", "Cantidad", "Venta CLP"])
    for row in detail:
        sheet.append([safe_cell(value) for value in row.values()])
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def export_pdf(result):
    output = BytesIO()
    pdf = canvas.Canvas(output)
    pdf.setTitle("Reporte VentasETL AI")
    pdf.drawString(60, 780, "VentasETL AI | Resumen")
    pdf.drawString(60, 750, f"Ventas netas: CLP {result['ventas']:,}")
    pdf.drawString(60, 730, f"Órdenes: {result['ordenes']:,}")
    pdf.drawString(60, 710, f"Ticket promedio: CLP {result['ticket']:,}")
    pdf.drawString(60, 690, f"Período con datos: {result['desde'] or 'N/D'} a {result['hasta'] or 'N/D'}")
    pdf.save()
    return output.getvalue()

