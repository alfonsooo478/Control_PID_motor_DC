"""Simulación de un escenario del control PID de velocidad."""

import numpy as np

from controlador_pid import ControladorPID
from planta_motor import PlantaMotor
from sensor import Sensor
from sistema_lazo_cerrado import SistemaLazoCerrado

PASOS = 1000
DT = 0.01  # s
REFERENCIA_RPM = 1500.0
DESVIACION_RUIDO_RPM = 18.0
PROBABILIDAD_PICO = 0.006
AMPLITUD_PICO_RPM = 90.0
CARGA_EQUIVALENTE_V = 5.0
SEMILLA = 42
GANANCIAS_PID = (0.02, 0.03, 0.0001)
LIMITE_VOLTAJE_V = 24.0
VELOCIDAD_MAXIMA_RPM = 3000.0
CONSTANTE_TIEMPO_S = 0.5
CAPACIDAD_HISTORIAL = 10
INTERVALOS_CARGA_S = ((2.0, 2.5), (6.0, 6.4))


def simular(
    numero_pasos: int = PASOS,
    paso_tiempo: float = DT,
    referencia_rpm: float = REFERENCIA_RPM,
    desviacion_ruido_rpm: float = DESVIACION_RUIDO_RPM,
    semilla: int = SEMILLA,
    probabilidad_pico: float = PROBABILIDAD_PICO,
    amplitud_pico_rpm: float = AMPLITUD_PICO_RPM,
    carga_equivalente_v: float = CARGA_EQUIVALENTE_V,
) -> dict[str, np.ndarray]:
    """Prepara ruido y pulsos; ejecuta el lazo causal paso a paso."""
    if (numero_pasos <= 0 or paso_tiempo <= 0
            or desviacion_ruido_rpm < 0 or amplitud_pico_rpm < 0
            or carga_equivalente_v < 0
            or not 0 <= probabilidad_pico <= 1):
        raise ValueError(
            "Revise pasos, tiempo, ruido, probabilidad y carga"
        )

    motor = PlantaMotor(
        "MOTOR-01", VELOCIDAD_MAXIMA_RPM, LIMITE_VOLTAJE_V, CONSTANTE_TIEMPO_S
    )
    sensor = Sensor("SENSOR-01")
    controlador = ControladorPID(
        "PID-01", *GANANCIAS_PID, LIMITE_VOLTAJE_V, CAPACIDAD_HISTORIAL
    )
    sistema = SistemaLazoCerrado(controlador, motor, sensor)
    sistema.set_velocidad_deseada(referencia_rpm)

    tiempo = np.arange(1, numero_pasos + 1) * paso_tiempo
    rng = np.random.default_rng(semilla)
    ruido_gaussiano = rng.normal(
        0.0, desviacion_ruido_rpm, size=numero_pasos
    )
    hay_pico = rng.random(numero_pasos) < probabilidad_pico
    signos = rng.choice((-1.0, 1.0), size=numero_pasos)
    picos_sensor = hay_pico * signos * amplitud_pico_rpm
    ruido = ruido_gaussiano + picos_sensor

    # Dos pulsos de carga. El motor los siente después de calcular el PID.
    inicios, finales = np.asarray(INTERVALOS_CARGA_S).T
    ventanas_carga = np.any(
        (tiempo[:, None] >= inicios) & (tiempo[:, None] < finales), axis=1
    )
    carga = np.where(ventanas_carga, carga_equivalente_v, 0.0)
    resultados = {
        "tiempo": tiempo,
        "referencia": np.full(numero_pasos, referencia_rpm),
        "velocidad_real": np.empty(numero_pasos),
        "velocidad_medida": np.empty(numero_pasos),
        "error": np.empty(numero_pasos),
        "voltaje": np.empty(numero_pasos),
        "ruido": ruido,
        "ruido_gaussiano": ruido_gaussiano,
        "picos_sensor": picos_sensor,
        "carga_equivalente": carga,
    }

    for k in range(numero_pasos):
        estado = sistema.ejecutar_paso(
            paso_tiempo, float(ruido[k]), float(carga[k])
        )
        resultados["velocidad_real"][k] = estado["velocidad_motor"]
        resultados["velocidad_medida"][k] = estado["velocidad_medida"]
        resultados["error"][k] = estado["error"]
        resultados["voltaje"][k] = estado["voltaje"]

    return resultados
