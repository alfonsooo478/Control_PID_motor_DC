"""Escenarios e indicadores para comparar las dos simulaciones."""

from pathlib import Path

from metricas import TOLERANCIA_SATURACION_V, calcular_metricas
from simulacion import (
    AMPLITUD_PICO_RPM,
    CAPACIDAD_HISTORIAL,
    CARGA_EQUIVALENTE_V,
    CONSTANTE_TIEMPO_S,
    DESVIACION_RUIDO_RPM,
    DT,
    GANANCIAS_PID,
    INTERVALOS_CARGA_S,
    LIMITE_VOLTAJE_V,
    PASOS,
    PROBABILIDAD_PICO,
    REFERENCIA_RPM,
    SEMILLA,
    VELOCIDAD_MAXIMA_RPM,
    simular,
)

IDEAL = "sin_perturbaciones"
PERTURBADO = "con_ruido_y_carga"
NOMBRES = {IDEAL: "Sin perturbaciones", PERTURBADO: "Con ruido y carga"}
INDICADORES = {
    "velocidad_final_rpm": "Velocidad final del motor [RPM]",
    "error_final_real_rpm": "Error final de velocidad [RPM]",
    "sobreimpulso_pct": "Sobreimpulso [%]",
    "rmse_rpm": "Raíz del error cuadrático medio [RPM]",
    "establecimiento_2pct_s": (
        "Tiempo de establecimiento en la banda del 2 % [s]"
    ),
    "saturacion_pct": "Muestras con voltaje saturado [%]",
    "voltaje_maximo_v": "Voltaje máximo aplicado [V]",
    "voltaje_minimo_v": "Voltaje mínimo aplicado [V]",
}


def comparar_escenarios() -> tuple[dict, dict]:
    """Ejecuta ambos casos desde cero y reúne su configuración y métricas."""
    parametros = {
        "numero_pasos": PASOS,
        "paso_tiempo": DT,
        "referencia_rpm": REFERENCIA_RPM,
        "semilla": SEMILLA,
    }
    configuracion = {
        "numero_pasos": PASOS,
        "tiempo_muestreo_s": DT,
        "duracion_s": PASOS * DT,
        "referencia_rpm": REFERENCIA_RPM,
        "semilla": SEMILLA,
        "ganancias_pid": dict(zip(("kp", "ki", "kd"), GANANCIAS_PID)),
        "limite_voltaje_v": LIMITE_VOLTAJE_V,
        "tolerancia_saturacion_v": TOLERANCIA_SATURACION_V,
        "capacidad_historial": CAPACIDAD_HISTORIAL,
        "motor": {
            "velocidad_maxima_rpm": VELOCIDAD_MAXIMA_RPM,
            "constante_tiempo_s": CONSTANTE_TIEMPO_S,
        },
        "estado_inicial": {
            "velocidad_motor_rpm": 0.0,
            "ultima_medicion_rpm": 0.0,
            "error_acumulado_rpm_s": 0.0,
            "historial_errores_rpm": [],
        },
    }
    perturbaciones = {
        IDEAL: (0.0, 0.0, 0.0, 0.0),
        PERTURBADO: (
            DESVIACION_RUIDO_RPM, PROBABILIDAD_PICO,
            AMPLITUD_PICO_RPM, CARGA_EQUIVALENTE_V,
        ),
    }
    escenarios = {}
    for nombre, (desviacion, probabilidad, amplitud, carga) in (
        perturbaciones.items()
    ):
        ajustes = {
            "desviacion_ruido_rpm": desviacion,
            "probabilidad_pico": probabilidad,
            "amplitud_pico_rpm": amplitud,
            "carga_equivalente_v": carga,
        }
        datos = simular(**parametros, **ajustes)
        escenarios[nombre] = {
            "perturbaciones": {
                **ajustes,
                "media_ruido_gaussiano_rpm": 0.0,
                "intervalos_carga_s": INTERVALOS_CARGA_S if carga else (),
            },
            "metricas": calcular_metricas(datos, LIMITE_VOLTAJE_V),
            "series_temporales": datos,
        }
    return configuracion, escenarios


def filas_indicadores(escenarios: dict) -> list[tuple[str, str, str]]:
    """Prepara los valores de la tabla para consola e informe."""
    filas = []
    for clave, etiqueta in INDICADORES.items():
        valores = []
        for nombre in (IDEAL, PERTURBADO):
            valor = escenarios[nombre]["metricas"][clave]
            if valor is None:
                texto = ("No alcanzado" if clave == "establecimiento_2pct_s"
                         else "No definido")
            else:
                texto = f"{valor:.2f}"
            valores.append(texto)
        filas.append((etiqueta, *valores))
    return filas


def mostrar_indicadores(filas: list[tuple[str, str, str]]) -> None:
    """Muestra los ocho indicadores en dos columnas alineadas."""
    ancho = max(len(etiqueta) for etiqueta, _, _ in filas) + 2
    izquierda, derecha = NOMBRES[IDEAL], NOMBRES[PERTURBADO]
    print("Simulación terminada. Comparación de escenarios")
    print(f"{'Indicador':<{ancho}} {izquierda:>19}  {derecha:>19}")
    for etiqueta, ideal, perturbado in filas:
        print(f"{etiqueta:<{ancho}} {ideal:>19}  {perturbado:>19}")


def guardar_filas_latex(filas: list[tuple[str, str, str]], ruta: Path) -> None:
    """Guarda las filas tabulares para actualizar el informe con pdfLaTeX."""
    lineas = [
        "% Generado por main.py con las métricas de ambos escenarios.",
        r"\newcommand{\filasComparacion}{%",
    ]
    for etiqueta, ideal, perturbado in filas:
        etiqueta = etiqueta.replace("%", r"\%")
        ideal = ideal.replace(".", ",")
        perturbado = perturbado.replace(".", ",")
        lineas.append(f"{etiqueta} & {ideal} & {perturbado} " + r"\\")
    lineas.append("}")
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
