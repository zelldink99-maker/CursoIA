from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO

import re
from pathlib import Path
from zipfile import ZipFile

import xlrd
from openpyxl import load_workbook

REQUIRED = ("id_venta", "fecha", "id_producto", "categoria", "region",
            "cantidad", "precio_unitario_clp")
OPTIONAL = ("id_linea", "descuento_clp", "estado")
MAX_BYTES = 20 * 1024 * 1024
MAX_CELLS = 1_000_000


def sheets(path: Path, suffix: str):
    if suffix == ".xlsx":
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > 2000 or sum(item.file_size for item in entries) > 80 * 1024**2:
                raise ValueError("El Excel excede el tamaño descomprimido permitido.")
            for item in entries:
                name = item.filename.lower()
                if item.flag_bits & 1 or any(part in name for part in (
                    "vbaproject", "macrosheets", "externallinks", "embeddings"
                )):
                    raise ValueError("El Excel contiene macros, vínculos, objetos o cifrado.")
        content = path.read_bytes()
        book = load_workbook(BytesIO(content), read_only=True, data_only=False, keep_links=False)
        try:
            cached = load_workbook(BytesIO(content), read_only=True, data_only=True, keep_links=False)
            try:
                results = {}
                cells = 0
                for sheet in book.worksheets:
                    if (sheet.max_column or 0) > 100 or (sheet.max_row or 0) > 100001:
                        raise ValueError("La hoja excede los límites de filas o columnas.")
                    rows = []
                    for row, values in zip(sheet.iter_rows(), cached[sheet.title].iter_rows()):
                        cells += len(row)
                        if len(rows) >= 100001 or len(row) > 100 or cells > MAX_CELLS:
                            raise ValueError("El libro excede los límites de filas o columnas.")
                        rows.append([
                            cached_cell.value if getattr(cell, "data_type", "") == "f" else cell.value
                            for cell, cached_cell in zip(row, values)
                        ])
                    results[sheet.title] = rows
                return results
            finally:
                cached.close()
        finally:
            book.close()
    if suffix != ".xls":
        raise ValueError("Selecciona un archivo .xlsx o .xls.")
    book = xlrd.open_workbook(path, on_demand=True)
    try:
        results = {}
        cells = 0
        for sheet in book.sheets():
            cells += sheet.ncols * sheet.nrows
            if sheet.ncols > 100 or sheet.nrows > 100001 or cells > MAX_CELLS:
                raise ValueError("La hoja excede los límites de filas o columnas.")
            results[sheet.name] = [
                [xlrd.xldate_as_datetime(cell.value, book.datemode)
                 if cell.ctype == xlrd.XL_CELL_DATE else cell.value
                 for cell in sheet.row(index)]
                for index in range(sheet.nrows)
            ]
        return results
    finally:
        book.release_resources()


def headings(rows):
    return [str(value or "").strip() for value in rows[0]] if rows else []


def integer(value, minimum, currency=False):
    if isinstance(value, str):
        value = value.strip()
        if currency and re.fullmatch(r"(?:CLP|\$)\s*(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+)", value):
            value = re.sub(r"[^0-9]", "", value)
        elif not re.fullmatch(r"[0-9]+", value):
            raise ValueError("Formato numérico ambiguo. Usa una celda numérica o un entero.")
    number = Decimal(str(value))
    if (not number.is_finite() or number != number.to_integral_value()
            or not minimum <= number <= 10**12):
        raise ValueError("Cantidad o importe CLP fuera de rango.")
    return int(number)


def sale_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    value = str(value).strip()
    if re.fullmatch(r"[0-9]{2}[/\-][0-9]{2}[/\-][0-9]{4}", value):
        return datetime.strptime(value.replace("-", "/"), "%d/%m/%Y").date()
    return date.fromisoformat(value)


def validate(rows, mapping):
    columns = headings(rows)
    selected = {field: mapping.get(field, field) for field in REQUIRED + OPTIONAL}
    if any(columns.count(selected[field]) != 1 for field in REQUIRED):
        raise ValueError("Completa el mapeo de todos los campos obligatorios.")
    indexes = {field: columns.index(header) for field, header in selected.items()
               if header and columns.count(header) == 1}
    if len(set(indexes.values())) != len(indexes):
        raise ValueError("Cada campo necesita una columna diferente.")
    sales, rejected, seen = [], [], set()
    for index, row in enumerate(rows[1:], 2):
        if not any(value is not None and value != "" for value in row):
            continue
        values = {field: row[position] if position < len(row) else None
                  for field, position in indexes.items()}
        try:
            identifiers = [str(values[field]).strip() if values[field] is not None else ""
                           for field in ("id_venta", "id_producto", "categoria", "region")]
            if any(not value or len(value) > 120 for value in identifiers):
                raise ValueError("Falta un identificador, producto, categoría o región válidos.")
            sale, product, category, region = identifiers
            day = sale_date(values["fecha"])
            quantity = integer(values["cantidad"], 1)
            if quantity > 2_147_483_647:
                raise ValueError("Cantidad fuera de rango.")
            price = integer(values["precio_unitario_clp"], 0, currency=True)
            discount = integer(values.get("descuento_clp") or 0, 0, currency=True)
            net = quantity * price - discount
            if not 0 <= net < 10**20:
                raise ValueError("Descuento o total fuera de rango.")
            if str(values.get("estado") or "").strip().casefold() not in ("", "completada", "pagada"):
                raise ValueError("Estado excluido de las ventas de la demo.")
            raw_line = values.get("id_linea")
            line = str(raw_line).strip() if raw_line is not None else ""
            if ("id_linea" in indexes and not line) or len(line) > 120:
                raise ValueError("Completa el identificador de línea.")
            key = (sale, line)
            if key in seen:
                raise ValueError("Clave de venta duplicada.")
            seen.add(key)
            sales.append((sale, line, day, product, category, region, quantity, net, index))
        except (ValueError, InvalidOperation, TypeError) as error:
            reason = str(error) if isinstance(error, ValueError) and not str(error).startswith(
                "Invalid isoformat"
            ) else "Fecha, cantidad o importe inválido."
            rejected.append({"fila": index, "motivo": reason[:160]})
    return sales, rejected


