"""Figuras vectoriales de la respuesta al escalón."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def guardar_respuesta(datos: dict[str, np.ndarray], ruta: str | Path) -> None:
    """Guarda respuesta y esfuerzo de control con caption inferior."""
    plt.switch_backend("Agg")
    fig, (ax, esfuerzo) = plt.subplots(
        2, 1, figsize=(7.4, 6.2), sharex=True,
        gridspec_kw={"height_ratios": [2.3, 1.0]}
    )
    tiempo = datos["tiempo"]
    ax.plot(tiempo, datos["velocidad_medida"], ":", color="#777777",
            linewidth=0.8, alpha=0.65, label="Medición ruidosa")
    ax.plot(tiempo, datos["referencia"], "--", color="#D55E00",
            linewidth=1.5, label="Referencia")
    ax.plot(tiempo, datos["velocidad_real"], "-", color="#0072B2",
            linewidth=1.8, label="Velocidad real")
    ax.set_ylabel("Velocidad [RPM]")
    ax.legend(loc="lower right", fontsize=8)

    esfuerzo.plot(tiempo, datos["voltaje"], "-", color="#0072B2",
                  linewidth=1.1, label="Voltaje PID")
    esfuerzo.plot(tiempo, datos["carga_equivalente"], "--",
                  color="#009E73", linewidth=1.4,
                  label="Carga equivalente")
    esfuerzo.set_ylabel("Voltaje [V]")
    esfuerzo.set_xlabel("Tiempo [s]")
    esfuerzo.legend(loc="upper right", fontsize=8)
    for eje in (ax, esfuerzo):
        eje.grid(True, color="#BBBBBB", linewidth=0.6)
    fig.subplots_adjust(bottom=0.16, left=0.13, right=0.97,
                        top=0.97, hspace=0.12)
    fig.text(0.5, 0.06,
             "Figura 1. Respuesta al escalón con ruido, picos del sensor "
             "y dos pulsos de carga.",
             ha="center", fontsize=9)
    fig.savefig(ruta, format="pdf")
    plt.close(fig)


def _marcar_carga(eje, datos: dict[str, np.ndarray]) -> None:
    """Sombrea cada tramo donde la serie de carga tiene valores no nulos."""
    tiempo = datos["tiempo"]
    activa = (datos["carga_equivalente"] != 0).astype(int)
    cambios = np.diff(activa, prepend=0, append=0)
    inicios = np.flatnonzero(cambios == 1)
    finales = np.flatnonzero(cambios == -1)
    for i, (inicio, final) in enumerate(zip(inicios, finales)):
        eje.axvspan(
            tiempo[inicio], tiempo[min(final, len(tiempo) - 1)],
            facecolor="#D6E9D9", edgecolor="#467454", linewidth=0.7,
            label="Pulso de carga" if i == 0 else None, zorder=0,
        )


def _trazar_velocidad(eje, datos: dict[str, np.ndarray]) -> None:
    """Dibuja referencia, velocidad real y, si hay ruido, la medición."""
    tiempo = datos["tiempo"]
    eje.plot(tiempo, datos["referencia"], "--", color="#B64712",
             linewidth=1.4, label="Referencia", zorder=3)
    eje.plot(tiempo, datos["velocidad_real"], "-", color="#00679A",
             linewidth=1.6, label="Velocidad real")
    if np.any(datos["ruido"]):
        eje.plot(tiempo, datos["velocidad_medida"], ":", color="#545454",
                 linewidth=0.9, alpha=0.8, label="Velocidad medida",
                 zorder=2)
    _marcar_carga(eje, datos)
    eje.set_ylabel("Velocidad [RPM]")
    eje.legend(loc="lower right", fontsize=9)


def guardar_comparacion(
    ideal: dict[str, np.ndarray], perturbado: dict[str, np.ndarray],
    ruta: Path,
) -> None:
    """Exporta los dos escenarios lado a lado con escalas compartidas."""
    plt.switch_backend("Agg")
    fig, ejes = plt.subplots(1, 2, figsize=(9.6, 4.0), sharex=True,
                             sharey=True)
    casos = ((ideal, "(a) Sin perturbaciones"),
             (perturbado, "(b) Con ruido y carga"))
    for eje, (datos, etiqueta) in zip(ejes, casos):
        _trazar_velocidad(eje, datos)
        eje.set_xlabel(f"Tiempo [s]\n{etiqueta}", labelpad=5)
        eje.tick_params(labelleft=True)
        eje.grid(True, color="#CCCCCC", linewidth=0.6)
    ejes[0].set_xlim(0.0, ideal["tiempo"][-1])
    fig.subplots_adjust(left=0.09, right=0.98, top=0.96, bottom=0.24,
                        wspace=0.23)
    fig.text(0.5, 0.035,
             "Respuesta al escalón en ambos escenarios. "
             "Las bandas indican pulsos de carga.",
             ha="center", fontsize=10)
    fig.savefig(ruta, format="pdf")
    plt.close(fig)


def guardar_detalle(
    datos: dict[str, np.ndarray], limite_voltaje_v: float, ruta: Path,
) -> None:
    """Exporta velocidad, error que usa el PID y voltaje de control."""
    plt.switch_backend("Agg")
    fig, (velocidad, error, voltaje) = plt.subplots(
        3, 1, figsize=(7.4, 6.3), sharex=True
    )
    tiempo = datos["tiempo"]
    _trazar_velocidad(velocidad, datos)
    _marcar_carga(error, datos)
    _marcar_carga(voltaje, datos)

    error.plot(tiempo, datos["error"], "-", color="#794784", linewidth=1)
    error.axhline(0, color="#666666", linestyle=":", linewidth=0.8)
    error.set_ylabel("Error de seguimiento [RPM]")
    voltaje.plot(tiempo, datos["voltaje"], "-", color="#00679A",
                 linewidth=1.1, label="Voltaje de control")
    limite = f"±{limite_voltaje_v:g} V"
    voltaje.axhline(limite_voltaje_v, color="#B64712", linestyle="--",
                    linewidth=1.2, label=f"Límites ({limite})")
    voltaje.axhline(-limite_voltaje_v, color="#B64712", linestyle="--",
                    linewidth=1.2)
    voltaje.set_ylabel("Voltaje [V]")
    voltaje.set_xlabel("Tiempo [s]")
    voltaje.legend(loc="center right", bbox_to_anchor=(0.99, 0.25),
                   fontsize=8)
    voltaje.set_xlim(0.0, tiempo[-1])
    for eje in (velocidad, error, voltaje):
        eje.grid(True, color="#CCCCCC", linewidth=0.6)
    fig.align_ylabels()
    fig.subplots_adjust(left=0.15, right=0.97, top=0.96, bottom=0.14,
                        hspace=0.19)
    fig.text(0.5, 0.035,
             "Velocidad, error y voltaje del escenario perturbado.",
             ha="center", fontsize=9)
    fig.savefig(ruta, format="pdf")
    plt.close(fig)


def guardar_tabla_pdf(
    filas: list[tuple[str, str, str]],
    escenarios: tuple[str, str],
    configuracion: dict,
    ruta: Path,
) -> None:
    """Exporta en una página los mismos indicadores que muestra la consola."""
    plt.switch_backend("Agg")
    fig = plt.figure(figsize=(29.7 / 2.54, 21 / 2.54))
    eje = fig.add_axes((0, 0, 1, 1))
    eje.axis("off")
    tinta = "#253748"
    encabezados = ("#334554", "#28566A", "#2D6255")
    franjas = (
        ("#FFFFFF", "#F1F7FA", "#F1F8F4"),
        ("#F5F6F7", "#E7F0F5", "#E7F2EC"),
    )
    referencia = f"{configuracion['referencia_rpm']:g}"
    duracion = f"{configuracion['duracion_s']:g}"
    fig.text(0.075, 0.86, "Comparación de escenarios del PID",
             fontsize=24, color=tinta, weight="semibold")
    fig.text(
        0.075, 0.802,
        f"Referencia de {referencia} RPM  ·  {duracion} s de simulación"
        f"  ·  Pasos por escenario: {configuracion['numero_pasos']}",
        fontsize=12, color="#4B5C6A",
    )
    datos = [
        (etiqueta, ideal.replace(".", ","), perturbado.replace(".", ","))
        for etiqueta, ideal, perturbado in filas
    ]
    tabla = eje.table(
        cellText=datos, colLabels=("Indicador", *escenarios),
        colWidths=(0.54, 0.23, 0.23), bbox=(0.075, 0.13, 0.85, 0.61),
        cellLoc="right", colLoc="center",
    )
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(13)
    for (fila, columna), celda in tabla.get_celld().items():
        celda.PAD = 0.045 if columna == 0 else 0.13
        celda.set_edgecolor("#FFFFFF")
        celda.set_linewidth(0.9)
        texto = celda.get_text()
        if columna == 0:
            texto.set_ha("left")
        if fila == 0:
            celda.set_facecolor(encabezados[columna])
            texto.set_fontsize(12)
            texto.set_color("white")
            texto.set_weight("bold")
        else:
            celda.set_facecolor(franjas[(fila - 1) % 2][columna])
            texto.set_color(tinta)
    with plt.rc_context({"pdf.fonttype": 42}):
        fig.savefig(ruta, format="pdf")
    plt.close(fig)
