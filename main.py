"""Coordina la comparación de los casos ideal y perturbado."""

from pathlib import Path

from comparacion import (
    IDEAL,
    NOMBRES,
    PERTURBADO,
    comparar_escenarios,
    filas_indicadores,
    guardar_filas_latex,
    mostrar_indicadores,
)
from exportar_resultados import exportar_json
from grafico import (
    guardar_comparacion,
    guardar_detalle,
    guardar_respuesta,
    guardar_tabla_pdf,
)
from simulacion import simular as simular


def main(directorio: Path = Path(".")) -> None:
    """Ejecuta la comparación y guarda sus tablas, gráficos y series."""
    configuracion, escenarios = comparar_escenarios()
    ideal = escenarios[IDEAL]["series_temporales"]
    perturbado = escenarios[PERTURBADO]["series_temporales"]
    filas = filas_indicadores(escenarios)

    carpeta = directorio / "resultados"
    carpeta.mkdir(parents=True, exist_ok=True)
    comparacion_pdf = carpeta / "comparacion_escenarios_pid.pdf"
    detalle_pdf = carpeta / "respuesta_detallada_pid.pdf"
    tabla_pdf = carpeta / "tabla_comparacion_pid.pdf"
    ruta_json = carpeta / "resultados_comparacion_pid.json"

    respuesta_pdf = carpeta / "respuesta_escalon_pid_ieee.pdf"
    guardar_respuesta(perturbado, respuesta_pdf)
    guardar_comparacion(ideal, perturbado, comparacion_pdf)
    limite = configuracion["limite_voltaje_v"]
    guardar_detalle(perturbado, limite, detalle_pdf)
    exportar_json(configuracion, escenarios, ruta_json)
    guardar_filas_latex(filas, carpeta / "tabla_comparacion_pid.tex")
    encabezados = (NOMBRES[IDEAL], NOMBRES[PERTURBADO])
    guardar_tabla_pdf(filas, encabezados, configuracion, tabla_pdf)

    mostrar_indicadores(filas)
    print(f"\nGráfico comparativo: {comparacion_pdf}")
    print(f"Respuesta detallada: {detalle_pdf}")
    print(f"Respuesta al escalón: {respuesta_pdf}")
    print(f"Tabla de indicadores: {tabla_pdf}")
    print(f"Series y métricas en JSON: {ruta_json}")


if __name__ == "__main__":
    main()
