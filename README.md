# Control PID de velocidad para un motor DC — Entrega final

Proyecto de EL4203 Programación Avanzada, opción B. El programa mide la
velocidad de un motor DC, calcula un voltaje con un controlador PID y actualiza
la velocidad en pasos de tiempo. La entrega final compara una simulación ideal
con otra que incluye ruido de medición, picos del sensor y pulsos de carga.

## Archivos

| Archivo | Función |
|---|---|
| `componente_control.py` | Clase base con el identificador común. |
| `controlador_pid.py` | Calcula el voltaje proporcional, integral y derivativo. |
| `planta_motor.py` | Mantiene privada la velocidad y la actualiza gradualmente. |
| `sensor.py` | Mide la velocidad del motor. |
| `sistema_lazo_cerrado.py` | Conecta sensor, controlador y motor. |
| `buffer_errores.py` | Guarda los últimos errores en una cola FIFO. |
| `procesamiento_recursivo.py` | Suma recursivamente los errores recientes. |
| `simulacion.py` | Configura y ejecuta un escenario. |
| `comparacion.py` | Ejecuta ambos escenarios y prepara la tabla de indicadores. |
| `metricas.py` | Calcula los indicadores de velocidad y voltaje. |
| `grafico.py` | Genera los gráficos y la tabla de indicadores en PDF vectorial. |
| `exportar_resultados.py` | Guarda la configuración, los indicadores y las series en JSON. |
| `main.py` | Coordina la comparación y la generación de archivos. |

## Ejecución

Se necesita Python 3.10 o posterior. Desde la carpeta del repositorio:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Los dos escenarios usan una referencia de 1500 RPM, los mismos parámetros PID,
1000 pasos de 0,01 s y una semilla fija. La consola presenta una tabla de ocho
indicadores. La ejecución genera estos archivos:

- `resultados/respuesta_escalon_pid_ieee.pdf` contiene la respuesta del escenario perturbado.
- `resultados/comparacion_escenarios_pid.pdf` muestra ambas respuestas con la misma escala.
- `resultados/respuesta_detallada_pid.pdf` muestra velocidad, error de seguimiento y voltaje.
- `resultados/tabla_comparacion_pid.pdf` presenta los indicadores de ambos escenarios en un PDF.
- `resultados/resultados_comparacion_pid.json` guarda configuración, métricas y series.
- `resultados/tabla_comparacion_pid.tex` contiene la tabla para el informe.

## Cambios del Hito 2

Las clases del Hito 1 se separaron en archivos. `BufferErrores` usa
`collections.deque(maxlen=10)`: cada error nuevo entra al final y, cuando la
cola está llena, se descarta el más antiguo. El controlador toma de allí el
error anterior para la derivada. También calcula el promedio de los errores
recientes mediante `suma_recursiva()` y lo integra en cada paso. El caso base de
la recursión es un historial vacío, cuya suma es cero.

La herencia desde `ComponenteControl`, la composición del sistema, el límite
de voltaje y la velocidad privada del motor se conservan.

## Complejidad Big-O

Sea `n` la cantidad de muestras guardadas, `N` la capacidad del buffer y `P`
la cantidad de pasos de simulación. Siempre se cumple `n ≤ N`.

| Operación | `deque` | `list` |
|---|---:|---:|
| Agregar al final | O(1) | O(1) amortizado |
| Quitar la más antigua | O(1) | O(n) con `pop(0)` |
| Recorrer o copiar el historial | O(n) | O(n) |
| Memoria para `N` muestras | O(N) | O(N) |

`list.pop(0)` desplaza los elementos restantes; `deque` evita ese costo. La
suma recursiva realiza una llamada por muestra: `T(n) = T(n-1) + O(1)`, por lo
que usa O(n) tiempo y O(n) memoria de pila. Cada paso del control copia y suma
el historial en O(n), y la simulación completa cuesta O(PN) en el peor caso.
Aquí `N=10`, por lo que la recursión tiene una profundidad pequeña.

## Comparación ante perturbaciones

NumPy prepara los vectores de ruido, picos y carga antes del lazo de control.
Las franjas de carga permiten seguir en el gráfico detallado cómo cambia
la velocidad, qué error recibe el PID y cuánto voltaje aplica para recuperar
la referencia.
