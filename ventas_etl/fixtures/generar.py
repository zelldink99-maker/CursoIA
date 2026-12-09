"""Crea entradas reproducibles para el ETL y copias tabulares para la demo."""

import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADERS = ("id_venta", "fecha", "id_producto", "categoria", "region",
           "cantidad", "precio_unitario_clp", "id_linea", "descuento_clp")
ALIASES = ("Pedido", "Día", "Producto", "Familia", "Región", "Unidades",
           "Precio CLP", "Línea", "Descuento CLP")


def sale(order, day, product, category, region, quantity, price, line="1", discount=0):
    return order, day, product, category, region, quantity, price, line, discount


VALID = [
    sale("D01", "2025-11-03", "CAF", "Alimentos", "Metropolitana", 2, 5000),
    sale("D02", "2025-11-12", "VAS", "Hogar", "Valparaíso", 1, 8000),
    sale("D03", "2025-12-03", "CAF", "Alimentos", "Biobío", 1, 5000),
    sale("D04", "2025-12-10", "LÁM", "Hogar", "Metropolitana", 1, 12000),
    sale("D05", "2026-11-02", "CAF", "Alimentos", "Metropolitana", 3, 5000, discount=1000),
    sale("D05", "2026-11-02", "VAS", "Hogar", "Metropolitana", 1, 8000, line="2"),
    sale("D06", "2026-11-08", "CAF", "Alimentos", "Biobío", 2, 5000),
    sale("D07", "2026-11-20", "LÁM", "Hogar", "Valparaíso", 1, 12000),
    sale("D08", "2026-12-03", "CAF", "Alimentos", "Metropolitana", 2, 5000),
    sale("D09", "2026-12-05", "VAS", "Hogar", "Biobío", 2, 8000, discount=1000),
    sale("D10", "2026-12-06", "LÁM", "Hogar", "Valparaíso", 1, 12000),
    sale("D11", "2026-12-07", "CAF", "Alimentos", "Biobío", 1, 5000),
]
FIRST_ERROR_SAMPLE = sale("E01", "2026-11-03", "CAF", "Alimentos", "Biobío", 1, 5000)
ERRORS = [
    FIRST_ERROR_SAMPLE, FIRST_ERROR_SAMPLE,
    sale("E02", "2026-02-30", "CAF", "Alimentos", "Biobío", 1, 5000),
    sale("E03", "2026-11-10", "CAF", "", "Biobío", 1, 5000),
    sale("E04", "2026-11-12", "VAS", "Hogar", "Valparaíso", 1, 8000, discount=9000),
    sale("E05", "2026-11-13", "VAS", "Hogar", "Valparaíso", 1, 8000),
]
MULTI = [(f"M{i:02}", *item[1:]) for i, item in enumerate(VALID[:8], 1)]
MISSING = [row[:4] + row[5:] for row in VALID[:3]]


def write_sample(root, name, worksheets):
    workbook = Workbook()
    workbook.remove(workbook.active)
    for title, headers, rows in worksheets:
        sheet = workbook.create_sheet(title)
        sheet.append(headers)
        for row in rows:
            sheet.append(row)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for index, header in enumerate(sheet[1], 1):
            header.font = Font(name="Calibri", bold=True, color="FFFFFF")
            header.fill = PatternFill("solid", fgColor="44326B")
            header.alignment = Alignment(vertical="center")
            sheet.column_dimensions[get_column_letter(index)].width = max(14, len(header.value) + 4)
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name="Calibri", size=10)
        filename = name if len(worksheets) == 1 else f"{name}_{title.lower()}"
        with (root / f"{filename}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            writer.writerows(rows)
    workbook.save(root / f"{name}.xlsx")


def generate(root):
    write_sample(root, "ventas_demo", [("Ventas", HEADERS, VALID)])
    write_sample(root, "ventas_con_errores", [("Ventas", HEADERS, ERRORS)])
    write_sample(root, "ventas_columnas_incompletas", [
        ("Ventas", HEADERS[:4] + HEADERS[5:], MISSING)
    ])
    write_sample(root, "ventas_varias_hojas", [
        ("Ventas", HEADERS, MULTI[:4]), ("Alias", ALIASES, MULTI[4:])
    ])


if __name__ == "__main__":
    generate(Path(__file__).parent)

