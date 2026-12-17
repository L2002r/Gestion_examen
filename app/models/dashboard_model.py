from models.db import consultar
from models.entities.despacho import Despacho

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]

# Todas las consultas parten de las mismas tablas relacionadas
BASE_FROM = """
    FROM despachos d
    JOIN cultivos c    ON c.id  = d.id_item
    JOIN categorias ca ON ca.id = c.id_categoria
    JOIN sedes s       ON s.id  = d.id_sede
    JOIN compradores p ON p.id  = d.id_persona
"""

INGRESO = "(d.kilos * d.precio_unitario)"
COSTO = "(d.kilos * d.costo_unitario)"


def _f(valor, decimales=2):
    return round(float(valor or 0), decimales)


def construir_where(filtros, solo_completadas=False, busqueda=None):
    """Arma el WHERE con parámetros (evita inyección SQL)."""
    condiciones, params = [], []
    if filtros.get("anio"):
        condiciones.append("YEAR(d.fecha) = %s")
        params.append(filtros["anio"])
    if filtros.get("mes"):
        condiciones.append("MONTH(d.fecha) = %s")
        params.append(filtros["mes"])
    if filtros.get("ciudad"):
        condiciones.append("s.ciudad = %s")
        params.append(filtros["ciudad"])
    if filtros.get("categoria"):
        condiciones.append("ca.id = %s")
        params.append(filtros["categoria"])
    if solo_completadas:
        condiciones.append("d.estado = 'Completada'")
    if busqueda:
        like = f"%{busqueda}%"
        condiciones.append(
            "(p.codigo LIKE %s OR p.segmento LIKE %s OR c.nombre LIKE %s OR "
            "ca.nombre LIKE %s OR s.ciudad LIKE %s OR s.zona LIKE %s OR "
            "d.estado LIKE %s OR d.fecha LIKE %s)")
        params.extend([like] * 8)
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    return where, tuple(params)


# ---------- Opciones de los filtros ----------
def obtener_opciones_filtros():
    anios = consultar("SELECT DISTINCT YEAR(fecha) AS anio FROM despachos ORDER BY anio DESC")
    ciudades = consultar("SELECT DISTINCT ciudad FROM sedes ORDER BY ciudad")
    categorias = consultar("SELECT id, nombre FROM categorias ORDER BY nombre")
    return {
        "anios": [a["anio"] for a in anios],
        "meses": [{"id": i + 1, "nombre": m} for i, m in enumerate(MESES)],
        "ciudades": [c["ciudad"] for c in ciudades],
        "categorias": categorias,
    }


# ---------- Indicadores (KPI) ----------
def obtener_kpis(filtros):
    where, params = construir_where(filtros)
    sql = f"""
        SELECT COUNT(*) AS total_operaciones,
               COALESCE(SUM(d.estado = 'Completada'), 0) AS completadas,
               COALESCE(SUM(d.estado = 'Cancelada'), 0)  AS canceladas,
               COALESCE(SUM(CASE WHEN d.estado = 'Completada' THEN {INGRESO} END), 0) AS ingresos,
               COALESCE(SUM(CASE WHEN d.estado = 'Completada' THEN {COSTO} END), 0)   AS costos
        {BASE_FROM} {where}
    """
    fila = consultar(sql, params)[0]
    ingresos, costos = _f(fila["ingresos"]), _f(fila["costos"])
    margen = round(ingresos - costos, 2)
    total = int(fila["total_operaciones"])
    return {
        "completadas": int(fila["completadas"]),
        "ingresos": ingresos,
        "margen_bruto": margen,
        "margen_pct": round(margen / ingresos * 100, 2) if ingresos else 0,
        "cancelaciones_pct": round(int(fila["canceladas"]) / total * 100, 2) if total else 0,
        "canceladas": int(fila["canceladas"]),
        "total_operaciones": total,
    }


# ---------- Gráficos ----------
def ingresos_por_ciudad(filtros):
    where, params = construir_where(filtros, solo_completadas=True)
    sql = f"""
        SELECT s.ciudad, SUM({INGRESO}) AS ingresos, SUM({INGRESO} - {COSTO}) AS margen
        {BASE_FROM} {where}
        GROUP BY s.ciudad ORDER BY ingresos DESC
    """
    filas = consultar(sql, params)
    return {"labels": [f["ciudad"] for f in filas],
            "ingresos": [_f(f["ingresos"]) for f in filas],
            "margen": [_f(f["margen"]) for f in filas]}


def ingresos_por_categoria(filtros):
    where, params = construir_where(filtros, solo_completadas=True)
    sql = f"""
        SELECT ca.nombre AS categoria, SUM({INGRESO}) AS ingresos
        {BASE_FROM} {where}
        GROUP BY ca.id, ca.nombre ORDER BY ingresos DESC
    """
    filas = consultar(sql, params)
    return {"labels": [f["categoria"] for f in filas],
            "valores": [_f(f["ingresos"]) for f in filas]}


def evolucion_mensual(filtros):
    where, params = construir_where(filtros, solo_completadas=True)
    sql = f"""
        SELECT DATE_FORMAT(d.fecha, '%%Y-%%m') AS periodo,
               SUM({INGRESO}) AS ingresos, SUM({INGRESO} - {COSTO}) AS margen
        {BASE_FROM} {where}
        GROUP BY periodo ORDER BY periodo
    """
    filas = consultar(sql, params)
    etiquetas = []
    for f in filas:
        anio, mes = f["periodo"].split("-")
        etiquetas.append(f"{MESES[int(mes) - 1][:3]} {anio}")
    return {"labels": etiquetas,
            "ingresos": [_f(f["ingresos"]) for f in filas],
            "margen": [_f(f["margen"]) for f in filas]}


def top_cultivos(filtros, limite=5):
    where, params = construir_where(filtros, solo_completadas=True)
    sql = f"""
        SELECT c.nombre AS cultivo, COUNT(*) AS operaciones, SUM(d.kilos) AS kilos
        {BASE_FROM} {where}
        GROUP BY c.id, c.nombre ORDER BY operaciones DESC, kilos DESC LIMIT %s
    """
    filas = consultar(sql, params + (limite,))
    return {"labels": [f["cultivo"] for f in filas],
            "operaciones": [int(f["operaciones"]) for f in filas],
            "kilos": [int(f["kilos"]) for f in filas]}


def obtener_dashboard(filtros):
    return {
        "kpis": obtener_kpis(filtros),
        "ciudades": ingresos_por_ciudad(filtros),
        "categorias": ingresos_por_categoria(filtros),
        "evolucion": evolucion_mensual(filtros),
        "ranking": top_cultivos(filtros),
    }


# ---------- Tabla de registros (búsqueda + paginación) ----------
def obtener_registros(filtros, busqueda="", pagina=1, por_pagina=10):
    where, params = construir_where(filtros, busqueda=busqueda)
    total = consultar(f"SELECT COUNT(*) AS n {BASE_FROM} {where}", params)[0]["n"]
    paginas = max(1, -(-total // por_pagina))
    pagina = min(max(1, pagina), paginas)
    sql = f"""
        SELECT d.id, d.fecha, p.codigo AS comprador, p.segmento, c.nombre AS cultivo,
               ca.nombre AS categoria, s.ciudad, s.zona, d.kilos, d.precio_unitario,
               ROUND({INGRESO}, 2) AS total, d.estado
        {BASE_FROM} {where}
        ORDER BY d.fecha DESC, d.id DESC
        LIMIT %s OFFSET %s
    """
    filas = consultar(sql, params + (por_pagina, (pagina - 1) * por_pagina))
    return {
        "registros": [Despacho.desde_fila(f).to_dict() for f in filas],
        "total": int(total),
        "pagina": pagina,
        "paginas": paginas,
        "por_pagina": por_pagina,
    }
