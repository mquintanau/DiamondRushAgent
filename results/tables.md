# Resultados (generado por experiments/make_figures.py)

## Tabla 1. Busqueda plana vs. agente jerarquico

Presupuesto: 60 s y 2M nodos por corrida. 18 niveles con mapeo boton-reja conocido.
'Exceso sobre optimo' se calcula solo en niveles donde BFS/A* hallaron el optimo.

| Algoritmo | Resueltos | Nodos (mediana) | Tiempo medio resueltos (s) | Exceso sobre optimo (%) |
|---|---|---|---|---|
| BFS | 11/18 | 262,157 | 1.02 | 0.0 |
| A* | 13/18 | 34,852 | 3.02 | 0.0 |
| WA* (w=2) | 14/18 | 8,689 | 3.24 | 0.8 |
| WA* (w=5) | 14/18 | 5,096 | 1.65 | 5.1 |
| Greedy + h original | 16/18 | 2,801 | 5.33 | 22.2 |
| Greedy + h admisible | 15/18 | 14,229 | 0.55 | 20.1 |
| Jerárquico | 17/18 | 13,699 | 1.17 | 12.3 |
| Portafolio | 18/18 | 13,699 | 3.95 | 12.3 |

## Tabla 2. Ablacion del agente jerarquico

| Variante | Resueltos | Llamadas A* (mediana) | Backtracks (total) | Tiempo total (s) |
|---|---|---|---|---|
| Agente completo | 17 | 23 | 761 | 81.0 |
| Sin proteger botones | 16 | 22 | 1051 | 95.1 |
| Sin vuelta atrás | 7 | 14 | 11 | 2.3 |
| Sin detectar callejones | 17 | 23 | 1107 | 86.5 |
| Sin elegir roca concreta | 15 | 19 | 875 | 89.8 |

## Tabla 3. Exploracion del mapeo boton-reja

Celdas de estrategia: movimientos extra sobre el oraculo / reinicios (promedio sobre mundos).

| Nivel | Hipotesis | Mundos resolubles | Oraculo (movs) | Sondear y reiniciar (original) | Descartar irresolubles + sondear | Optimista + replanificar |
|---|---|---|---|---|---|---|
| 8 | 2 | 1 | 53.0 | +2.0 / 1.0 | +0.0 / 0.0 | +0.0 / 0.0 |
| 9 | 6 | 1 | 89.0 | +21.0 / 2.0 | +0.0 / 0.0 | +0.0 / 0.0 |
| 14 | 24 | 2 | 93.0 | +16.0 / 3.0 | +5.0 / 1.0 | +0.0 / 0.0 |
| 17 | 6 | 5 | 110.8 | +16.6 / 2.0 | +14.8 / 1.8 | +7.4 / 0.2 |
| 18 | 6 | 6 | 82.7 | +5.0 / 2.0 | +5.0 / 2.0 | +5.0 / 0.5 |
| 19 | 2 | 2 | 66.0 | +3.0 / 1.0 | +3.0 / 1.0 | +25.5 / 0.5 |

## Tabla 4. Agentes LLM (resumen)

| agent | model | effort | episodios | resueltos | long_media | turnos_medios | deshacer | acciones_invalidas | costo_total_usd |
|---|---|---|---|---|---|---|---|---|---|
| llm_direct | claude-sonnet-5-5 | medium | 54 | 54 | 75.31 | 5.3 | 17 | 54 | 6.27 |
| llm_planner | claude-sonnet-5-5 | medium | 54 | 54 | 75.72 | 17.5 | 141 | 3 | 8.73 |

## Tabla 5. Longitud de la solucion: LLM vs. agentes clasicos

x = no resuelto. Para el LLM: promedio de los episodios resueltos.

| Nivel | Optimo (A*/BFS) | Greedy original | Jerarquico | LLM planner | LLM directo |
|---|---|---|---|---|---|
| 1 | 22.0 | 22.0 | 22.0 | 22.0 | 22.0 |
| 2 | 34.0 | 34.0 | 38.0 | 34.0 | 38.7 |
| 3 | 63.0 | 73.0 | 71.0 | 68.3 | 73.7 |
| 4 | 47.0 | 63.0 | 47.0 | 47.0 | 47.0 |
| 5 | 53.0 | 53.0 | 65.0 | 61.0 | 59.0 |
| 6 | - | 121.0 | 125.0 | 117.0 | 111.0 |
| 7 | 42.0 | 46.0 | 42.0 | 42.0 | 42.7 |
| 8 | 49.0 | 53.0 | 53.0 | 53.0 | 52.3 |
| 9 | 71.0 | 109.0 | 89.0 | 89.7 | 81.0 |
| 10 | - | x | 64.0 | 64.0 | 97.3 |
| 11 | - | 140.0 | x | 124.0 | 94.7 |
| 12 | 60.0 | 76.0 | 60.0 | 60.0 | 64.0 |
| 13 | 60.0 | 82.0 | 74.0 | 78.0 | 67.3 |
| 14 | 85.0 | 101.0 | 93.0 | 92.3 | 91.7 |
| 15 | 65.0 | x | 75.0 | 65.0 | 71.0 |
| 16 | 98.0 | 160.0 | 128.0 | 136.7 | 116.7 |
| 17 | - | 96.0 | 148.0 | 100.0 | 112.0 |
| 20 | - | 127.0 | 109.0 | 109.0 | 113.7 |
