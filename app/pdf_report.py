import base64
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle, PageBreak)

VERDE = colors.HexColor("#1F4D36")
VERDE_CLARO = colors.HexColor("#E7F0E4")
GRIS = colors.HexColor("#5B6B62")


def _dinero(valor):
    return f"$ {valor:,.2f}"


def _imagen(data_url, ancho_max):
    """Convierte la imagen base64 enviada por el navegador en un Image de reportlab."""
    try:
        contenido = base64.b64decode(data_url.split(",", 1)[1])
        lector = ImageReader(BytesIO(contenido))
        ancho, alto = lector.getSize()
        escala = ancho_max / ancho
        return Image(BytesIO(contenido), width=ancho_max, height=alto * escala)
    except Exception:
        return Paragraph("(gráfico no disponible)", getSampleStyleSheet()["Normal"])


def generar_pdf(dashboard, tabla, etiquetas_filtros, busqueda, imagenes, logo_path):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=1.5 * cm,
                            rightMargin=1.5 * cm, topMargin=1.3 * cm, bottomMargin=1.3 * cm,
                            title="Dashboard de comercialización agrícola")
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle("t", parent=estilos["Title"], textColor=VERDE, fontSize=18,
                            alignment=0, spaceAfter=2)
    sub = ParagraphStyle("s", parent=estilos["Normal"], textColor=GRIS, fontSize=9)
    h2 = ParagraphStyle("h2", parent=estilos["Heading2"], textColor=VERDE, fontSize=12,
                        spaceBefore=8, spaceAfter=4)
    celda = ParagraphStyle("c", parent=estilos["Normal"], fontSize=8)

    historia = []

    # Encabezado
    try:
        logo = Image(logo_path, width=1.4 * cm, height=1.4 * cm)
    except Exception:
        logo = ""
    cabecera = Table([[logo, [Paragraph("Examen Luis Roa", titulo),
                            Paragraph("Dashboard de comercialización agrícola", titulo),
                            Paragraph(f"Reporte generado el {datetime.now():%d/%m/%Y %H:%M}", sub)]]],
                     colWidths=[2 * cm, 24 * cm])
    cabecera.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    historia += [cabecera, Spacer(1, 6)]

    # Filtros activos
    filtros_txt = (f"<b>Año:</b> {etiquetas_filtros.get('anio', 'Todos')} &nbsp;&nbsp; "
                   f"<b>Mes:</b> {etiquetas_filtros.get('mes', 'Todos')} &nbsp;&nbsp; "
                   f"<b>Ciudad:</b> {etiquetas_filtros.get('ciudad', 'Todas')} &nbsp;&nbsp; "
                   f"<b>Categoría:</b> {etiquetas_filtros.get('categoria', 'Todas')}")
    if busqueda:
        filtros_txt += f" &nbsp;&nbsp; <b>Búsqueda en tabla:</b> {busqueda}"
    caja = Table([[Paragraph(filtros_txt, estilos["Normal"])]], colWidths=[26.5 * cm])
    caja.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), VERDE_CLARO),
                              ("BOX", (0, 0), (-1, -1), 0.5, VERDE),
                              ("PADDING", (0, 0), (-1, -1), 6)]))
    historia += [caja, Spacer(1, 8)]

    # KPI
    k = dashboard["kpis"]
    tarjetas = [
        ("Operaciones completadas", f"{k['completadas']:,}"),
        ("Total de ingresos", _dinero(k["ingresos"])),
        ("Margen bruto", f"{_dinero(k['margen_bruto'])} ({k['margen_pct']:.1f} %)"),
        ("Porcentaje de cancelaciones", f"{k['cancelaciones_pct']:.2f} %"),
    ]
    fila_t = [Paragraph(f"<font size=8 color='#5B6B62'>{t}</font>", estilos["Normal"]) for t, _ in tarjetas]
    fila_v = [Paragraph(f"<font size=13 color='#1F4D36'><b>{v}</b></font>", estilos["Normal"]) for _, v in tarjetas]
    kpis = Table([fila_t, fila_v], colWidths=[6.6 * cm] * 4)
    kpis.setStyle(TableStyle([("BOX", (0, 0), (0, -1), 0.8, VERDE), ("BOX", (1, 0), (1, -1), 0.8, VERDE),
                              ("BOX", (2, 0), (2, -1), 0.8, VERDE), ("BOX", (3, 0), (3, -1), 0.8, VERDE),
                              ("PADDING", (0, 0), (-1, -1), 6)]))
    historia += [kpis]

    # Gráficos (2 x 2)
    historia.append(Paragraph("Gráficos estadísticos", h2))
    orden = [("ciudades", "Ingresos por ciudad"), ("categorias", "Ingresos por categoría"),
             ("evolucion", "Evolución mensual"), ("ranking", "Top 5 cultivos más solicitados")]
    celdas = []
    for clave, nombre in orden:
        img = imagenes.get(clave)
        contenido = [Paragraph(f"<b>{nombre}</b>", celda),
                     _imagen(img, 11.2 * cm) if img else Paragraph("(sin imagen)", celda)]
        celdas.append(contenido)
    for fila in (celdas[:2], celdas[2:]):
        grilla = Table([fila], colWidths=[13.2 * cm, 13.2 * cm])
        grilla.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 4)]))
        historia.append(KeepTogether(grilla))

    # Tabla de registros (página actual)
    historia.append(Paragraph("Tabla de registros", h2))
    historia.append(Paragraph(
        f"Página {tabla['pagina']} de {tabla['paginas']} — {tabla['total']:,} registros con los filtros actuales",
        sub))
    historia.append(Spacer(1, 4))
    encabezado = ["ID", "Fecha", "Comprador", "Segmento", "Cultivo", "Categoría", "Sede",
                  "Kilos", "P. unit.", "Total", "Estado"]
    datos = [encabezado]
    for r in tabla["registros"]:
        datos.append([r["id"], r["fecha"], r["comprador"], r["segmento"], r["cultivo"], r["categoria"],
                      f"{r['ciudad']} - {r['zona']}", f"{r['kilos']:,}", f"{r['precio_unitario']:.2f}",
                      f"{r['total']:,.2f}", r["estado"]])
    anchos = [1.4, 2.3, 2.2, 2.9, 2.3, 2.5, 4.2, 1.8, 1.8, 2.3, 2.3]
    t = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, VERDE_CLARO]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B8C9BC")),
        ("ALIGN", (7, 0), (9, -1), "RIGHT"),
    ]))
    historia.append(t)

    def pie(canvas, documento):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GRIS)
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 0.8 * cm, f"Página {documento.page}")
        canvas.restoreState()

    doc.build(historia, onFirstPage=pie, onLaterPages=pie)
    buffer.seek(0)
    return buffer
