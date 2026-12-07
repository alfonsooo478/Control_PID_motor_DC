"""Métricas de la respuesta al escalón sobre arreglos NumPy."""

import numpy as np


TOLERANCIA_SATURACION_V = 0.001


def calcular_metricas(
    datos: dict[str, np.ndarray], voltaje_maximo: float
) -> dict[str, float | None]:
    """Resume la velocidad real y el esfuerzo de control."""
    nombres = ("tiempo", "referencia", "velocidad_real", "error", "voltaje")
    tamaños = [len(datos[nombre]) for nombre in nombres]
    if min(tamaños) == 0 or len(set(tamaños)) != 1:
        raise ValueError("Los arreglos deben ser no vacíos y del mismo largo")
    if any(not np.all(np.isfinite(datos[nombre])) for nombre in nombres):
        raise ValueError("Los arreglos deben contener valores finitos")
    if voltaje_maximo <= 0:
        raise ValueError("El voltaje máximo debe ser positivo")

    tiempo = datos["tiempo"]
    referencia = float(datos["referencia"][-1])
    velocidad = datos["velocidad_real"]
    voltaje = datos["voltaje"]
    desviacion = np.abs(velocidad - datos["referencia"])
    rmse = float(np.sqrt(np.mean(desviacion**2)))

    sobreimpulso = None
    establecimiento = None
    if referencia != 0:
        sobreimpulso = max(
            0.0, float(np.max(velocidad * np.sign(referencia))
                       - abs(referencia)) / abs(referencia) * 100.0
        )
        fuera = np.flatnonzero(desviacion > 0.02 * abs(referencia))
        if len(fuera) == 0:
            establecimiento = float(tiempo[0])
        elif fuera[-1] < len(tiempo) - 1:
            establecimiento = float(tiempo[fuera[-1] + 1])

    return {
        "velocidad_final_rpm": float(velocidad[-1]),
        "error_final_real_rpm": float(referencia - velocidad[-1]),
        "sobreimpulso_pct": sobreimpulso,
        "establecimiento_2pct_s": establecimiento,
        "rmse_rpm": rmse,
        "voltaje_minimo_v": float(np.min(voltaje)),
        "voltaje_maximo_v": float(np.max(voltaje)),
        "saturacion_pct": float(np.mean(
            np.isclose(np.abs(voltaje), voltaje_maximo, rtol=0.0,
                       atol=TOLERANCIA_SATURACION_V)
        ) * 100.0),
    }
