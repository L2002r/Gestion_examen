# Dashboard de comercialización agrícola (Flask + MySQL)

## Puesta en marcha
1. Inicia MySQL/MariaDB (XAMPP) y crea la base importando `database/agricultura.sql`
   (phpMyAdmin → Importar, o `mysql -u root < database/agricultura.sql` tras `CREATE DATABASE agricultura;`).
2. Revisa los datos de conexión en `.env` (usuario, contraseña, host).
3. Instala dependencias:
       python -m venv venv
       venv\Scripts\activate          (Windows)
       pip install -r requirements.txt
4. Ejecuta:
       cd app
       python app.py
5. Abre http://127.0.0.1:5000

## Estructura
- app/app.py ........... rutas Flask (vista, API JSON y exportación a PDF)
- app/config.py ........ configuración leída desde .env
- app/models/ .......... conexión (db.py), consultas SQL (dashboard_model.py) y entidades
- app/templates/ ....... base.html + plantillas Jinja (_filtros, _kpis, index)
- app/static/ .......... css, js e imágenes
- app/pdf_report.py .... genera el PDF con lo que se ve en pantalla
