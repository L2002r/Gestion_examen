// ---------- Utilidades ----------
const $ = (id) => document.getElementById(id);
const dinero = (v) => "$ " + Number(v).toLocaleString("es-EC", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const entero = (v) => Number(v).toLocaleString("es-EC");

const COLORES = { tinta: "#1F4D36", hoja: "#5E9B3C", maiz: "#E0A526", rio: "#2F6F8F", ciruela: "#8A4B7C" };

let graficos = {};
let paginaActual = 1;
let temporizador = null;

// Pinta fondo blanco en los gráficos para que el PDF no salga transparente
const fondoBlanco = {
    id: "fondoBlanco",
    beforeDraw(chart) {
        const ctx = chart.ctx;
        ctx.save();
        ctx.globalCompositeOperation = "destination-over";
        ctx.fillStyle = "#fff";
        ctx.fillRect(0, 0, chart.width, chart.height);
        ctx.restore();
    }
};
Chart.register(fondoBlanco);
Chart.defaults.font.family = '"Public Sans", system-ui, sans-serif';
Chart.defaults.color = "#3B4A41";

function filtrosActuales() {
    return {
        anio: $("f-anio").value,
        mes: $("f-mes").value,
        ciudad: $("f-ciudad").value,
        categoria: $("f-categoria").value
    };
}

function queryString(extra = {}) {
    const params = new URLSearchParams({ ...filtrosActuales(), ...extra });
    return params.toString();
}

function textoSeleccionado(id, porDefecto) {
    const sel = $(id);
    return sel.value ? sel.options[sel.selectedIndex].text : porDefecto;
}

function mostrarCargando(si) {
    $("cargando").classList.toggle("d-none", !si);
}

// ---------- Indicadores ----------
function actualizarKpis(k) {
    $("kpi-completadas").textContent = entero(k.completadas);
    $("kpi-completadas-nota").textContent = "de " + entero(k.total_operaciones) + " despachos";
    $("kpi-ingresos").textContent = dinero(k.ingresos);
    $("kpi-margen").textContent = dinero(k.margen_bruto);
    $("kpi-margen-pct").textContent = k.margen_pct.toFixed(1) + " % de los ingresos";
    $("kpi-cancel").textContent = k.cancelaciones_pct.toFixed(2) + " %";
    $("kpi-cancel-nota").textContent = entero(k.canceladas) + " despachos cancelados";
}

// ---------- Gráficos ----------
function crearOActualizar(id, config) {
    if (graficos[id]) {
        graficos[id].data = config.data;
        graficos[id].update();
    } else {
        graficos[id] = new Chart($("grafico-" + id), config);
    }
}

const opcionesDinero = {
    callbacks: { label: (c) => ` ${c.dataset.label || c.label}: ${dinero(c.parsed.y ?? c.parsed.x ?? c.parsed)}` }
};

function actualizarGraficos(d) {
    // 1) Barras: ingresos y margen por ciudad (clic = filtrar ciudad)
    crearOActualizar("ciudades", {
        type: "bar",
        data: {
            labels: d.ciudades.labels,
            datasets: [
                { label: "Ingresos", data: d.ciudades.ingresos, backgroundColor: COLORES.tinta },
                { label: "Margen bruto", data: d.ciudades.margen, backgroundColor: COLORES.maiz }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { tooltip: opcionesDinero, legend: { position: "bottom" } },
            scales: { y: { beginAtZero: true, ticks: { callback: (v) => "$ " + entero(v) } } },
            onClick: (e, els, chart) => {
                if (!els.length) return;
                seleccionarPorTexto("f-ciudad", chart.data.labels[els[0].index]);
            }
        }
    });

    // 2) Dona: ingresos por categoría (clic = filtrar categoría)
    crearOActualizar("categorias", {
        type: "doughnut",
        data: {
            labels: d.categorias.labels,
            datasets: [{ data: d.categorias.valores,
                         backgroundColor: [COLORES.hoja, COLORES.maiz, COLORES.rio, COLORES.ciruela],
                         borderColor: "#fff", borderWidth: 2 }]
        },
        options: {
            responsive: true, maintainAspectRatio: false, cutout: "55%",
            plugins: {
                legend: { position: "bottom" },
                tooltip: { callbacks: { label: (c) => {
                    const total = c.dataset.data.reduce((a, b) => a + b, 0);
                    const pct = total ? (c.parsed / total * 100).toFixed(1) : 0;
                    return ` ${c.label}: ${dinero(c.parsed)} (${pct} %)`;
                } } }
            },
            onClick: (e, els, chart) => {
                if (!els.length) return;
                seleccionarPorTexto("f-categoria", chart.data.labels[els[0].index]);
            }
        }
    });

    // 3) Líneas: evolución mensual
    crearOActualizar("evolucion", {
        type: "line",
        data: {
            labels: d.evolucion.labels,
            datasets: [
                { label: "Ingresos", data: d.evolucion.ingresos, borderColor: COLORES.rio,
                  backgroundColor: "rgba(47,111,143,.12)", fill: true, tension: .3, pointRadius: 3 },
                { label: "Margen bruto", data: d.evolucion.margen, borderColor: COLORES.hoja,
                  tension: .3, pointRadius: 3 }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: { tooltip: opcionesDinero, legend: { position: "bottom" } },
            scales: { y: { beginAtZero: true, ticks: { callback: (v) => "$ " + entero(v) } } }
        }
    });

    // 4) Ranking: top 5 cultivos
    crearOActualizar("ranking", {
        type: "bar",
        data: {
            labels: d.ranking.labels,
            datasets: [{ label: "Operaciones", data: d.ranking.operaciones,
                         backgroundColor: [COLORES.tinta, COLORES.hoja, COLORES.rio, COLORES.maiz, COLORES.ciruela] }]
        },
        options: {
            indexAxis: "y", responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: { callbacks: {
                    label: (c) => ` ${entero(c.parsed.x)} operaciones`,
                    afterLabel: (c) => ` ${entero(d.ranking.kilos[c.dataIndex])} kilos despachados`
                } }
            },
            scales: { x: { beginAtZero: true, ticks: { precision: 0 } } }
        }
    });
}

function seleccionarPorTexto(idSelect, texto) {
    const sel = $(idSelect);
    for (const op of sel.options) {
        if (op.text === texto) { sel.value = op.value; break; }
    }
    cargarTodo();
}

// ---------- Tabla con paginación ----------
function badgeEstado(estado) {
    const clase = estado === "Completada" ? "badge-completada" : "badge-cancelada";
    return `<span class="badge ${clase}">${estado}</span>`;
}

function dibujarTabla(r) {
    const cuerpo = $("tabla-cuerpo");
    if (!r.registros.length) {
        cuerpo.innerHTML = '<tr><td colspan="11" class="text-center text-muted py-4">No hay registros con estos criterios. Cambia los filtros o la búsqueda.</td></tr>';
    } else {
        cuerpo.innerHTML = r.registros.map((x) => `
            <tr>
                <td>${x.id}</td><td>${x.fecha}</td><td>${x.comprador}</td><td>${x.segmento}</td>
                <td>${x.cultivo}</td><td>${x.categoria}</td><td>${x.ciudad} - ${x.zona}</td>
                <td class="text-right">${entero(x.kilos)}</td>
                <td class="text-right">${x.precio_unitario.toFixed(2)}</td>
                <td class="text-right">${x.total.toLocaleString("es-EC", { minimumFractionDigits: 2 })}</td>
                <td>${badgeEstado(x.estado)}</td>
            </tr>`).join("");
    }
    const desde = r.total ? (r.pagina - 1) * r.por_pagina + 1 : 0;
    const hasta = Math.min(r.pagina * r.por_pagina, r.total);
    $("tabla-info").textContent = `Mostrando ${entero(desde)} a ${entero(hasta)} de ${entero(r.total)} registros`;
    dibujarPaginacion(r.pagina, r.paginas);
}

function dibujarPaginacion(actual, total) {
    const item = (pag, texto, activo = false, deshabilitado = false) =>
        `<li class="page-item ${activo ? "active" : ""} ${deshabilitado ? "disabled" : ""}">
            <a class="page-link" href="#" data-pagina="${pag}">${texto}</a></li>`;
    let html = item(actual - 1, "Anterior", false, actual === 1);
    const inicio = Math.max(1, actual - 2), fin = Math.min(total, actual + 2);
    if (inicio > 1) {
        html += item(1, "1");
        if (inicio > 2) html += item(0, "…", false, true);
    }
    for (let p = inicio; p <= fin; p++) html += item(p, p, p === actual);
    if (fin < total) {
        if (fin < total - 1) html += item(0, "…", false, true);
        html += item(total, entero(total));
    }
    html += item(actual + 1, "Siguiente", false, actual === total);
    $("paginacion").innerHTML = html;
}

async function cargarRegistros(pagina = 1) {
    paginaActual = pagina;
    const resp = await fetch(URLS.registros + "?" + queryString({ q: $("buscador").value.trim(), pagina }));
    const datos = await resp.json();
    paginaActual = datos.pagina;
    dibujarTabla(datos);
}

// ---------- Carga general ----------
async function cargarTodo() {
    mostrarCargando(true);
    try {
        const resp = await fetch(URLS.dashboard + "?" + queryString());
        const datos = await resp.json();
        actualizarKpis(datos.kpis);
        actualizarGraficos(datos);
        await cargarRegistros(1);
    } catch (err) {
        console.error(err);
        alert("No se pudo cargar la información. Revisa la conexión con la base de datos.");
    } finally {
        mostrarCargando(false);
    }
}

// ---------- Exportar a PDF ----------
async function exportarPdf() {
    mostrarCargando(true);
    try {
        const imagenes = {};
        for (const id of ["ciudades", "categorias", "evolucion", "ranking"]) {
            imagenes[id] = graficos[id].toBase64Image("image/png", 1);
        }
        const resp = await fetch(URLS.pdf, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                filtros: filtrosActuales(),
                etiquetas: {
                    anio: textoSeleccionado("f-anio", "Todos"),
                    mes: textoSeleccionado("f-mes", "Todos"),
                    ciudad: textoSeleccionado("f-ciudad", "Todas"),
                    categoria: textoSeleccionado("f-categoria", "Todas")
                },
                q: $("buscador").value.trim(),
                pagina: paginaActual,
                graficos: imagenes
            })
        });
        if (!resp.ok) throw new Error("Error al generar el PDF");
        const blob = await resp.blob();
        const enlace = document.createElement("a");
        enlace.href = URL.createObjectURL(blob);
        enlace.download = "dashboard_agricola.pdf";
        document.body.appendChild(enlace);
        enlace.click();
        enlace.remove();
        URL.revokeObjectURL(enlace.href);
    } catch (err) {
        console.error(err);
        alert("No se pudo generar el PDF.");
    } finally {
        mostrarCargando(false);
    }
}

// ---------- Eventos ----------
document.addEventListener("DOMContentLoaded", () => {
    ["f-anio", "f-mes", "f-ciudad", "f-categoria"].forEach((id) => $(id).addEventListener("change", cargarTodo));

    $("btn-limpiar").addEventListener("click", () => {
        $("form-filtros").reset();
        $("buscador").value = "";
        cargarTodo();
    });

    $("buscador").addEventListener("input", () => {
        clearTimeout(temporizador);
        temporizador = setTimeout(() => cargarRegistros(1), 300);
    });

    $("paginacion").addEventListener("click", (e) => {
        const enlace = e.target.closest("a[data-pagina]");
        if (!enlace) return;
        e.preventDefault();
        if (enlace.parentElement.classList.contains("disabled")) return;
        cargarRegistros(parseInt(enlace.dataset.pagina, 10));
    });

    $("btn-pdf").addEventListener("click", exportarPdf);
    cargarTodo();
});
