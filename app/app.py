from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file

from config import Config
from models import dashboard_model as modelo
from pdf_report import generar_pdf

app = Flask(__name__)
app.config.from_object(Config)


def _entero(valor):
    try:
        return int(valor) if valor not in (None, "") else None
    except (TypeError, ValueError):
        return None


def leer_filtros(origen):
    """Convierte los filtros recibidos (querystring o JSON) a valores seguros."""
    return {
        "anio": _entero(origen.get("anio")),
        "mes": _entero(origen.get("mes")),
        "ciudad": (origen.get("ciudad") or "").strip() or None,
        "categoria": _entero(origen.get("categoria")),
    }


@app.route("/")
def index():
    filtros = leer_filtros({})
    return render_template(
        "index.html",
        opciones=modelo.obtener_opciones_filtros(),
        kpis=modelo.obtener_kpis(filtros),
    )


@app.route("/api/dashboard")
def api_dashboard():
    return jsonify(modelo.obtener_dashboard(leer_filtros(request.args)))


@app.route("/api/registros")
def api_registros():
    pagina = _entero(request.args.get("pagina")) or 1
    busqueda = (request.args.get("q") or "").strip()
    return jsonify(modelo.obtener_registros(
        leer_filtros(request.args), busqueda, pagina, Config.REGISTROS_POR_PAGINA))


@app.route("/exportar/pdf", methods=["POST"])
def exportar_pdf():
    """Genera un PDF con lo que el usuario ve en pantalla en este momento."""
    datos = request.get_json(silent=True) or {}
    filtros = leer_filtros(datos.get("filtros", {}))
    busqueda = (datos.get("q") or "").strip()
    pagina = _entero(datos.get("pagina")) or 1

    dashboard = modelo.obtener_dashboard(filtros)
    tabla = modelo.obtener_registros(filtros, busqueda, pagina, Config.REGISTROS_POR_PAGINA)
    archivo = generar_pdf(
        dashboard=dashboard,
        tabla=tabla,
        etiquetas_filtros=datos.get("etiquetas", {}),
        busqueda=busqueda,
        imagenes=datos.get("graficos", {}),
        logo_path=app.root_path + "/static/img/logo.png",
    )
    nombre = f"dashboard_agricola_{datetime.now():%Y%m%d_%H%M}.pdf"
    return send_file(archivo, mimetype="application/pdf",
                     as_attachment=True, download_name=nombre)


if __name__ == "__main__":
    app.run(debug=True)
