# Proyecto final: de la búsqueda a los agentes en *Diamond Rush*

Bitácora del proyecto: pregunta, decisiones metodológicas, hallazgos y
salvedades. Para el resumen, la estructura del repositorio y los entregables, ver
el [`README`](../README.md). Los números exactos están en `results/tables.md`
(generado automáticamente) y las figuras en `results/figures/`.

## 1. Pregunta de investigación

> ¿Qué tipo de agente resuelve mejor rompecabezas de planificación con recursos
> irreversibles (trampas, rocas, llaves, botones): búsqueda en el espacio de
> estados, un agente jerárquico basado en submetas, o un agente LLM que planifica
> submetas y delega la ejecución en A*? ¿Y qué pasa cuando el agente no conoce
> parte de las reglas del nivel (qué botón abre qué reja)?

Objetivos específicos:

1. Construir un entorno *headless* reproducible a partir del agente original y
   validarlo contra él.
2. Comparar algoritmos de búsqueda (BFS, A*, Weighted A*, Greedy) con el agente
   original (Greedy + heurística ponderada) en éxito, costo computacional y
   optimalidad.
3. Diseñar un agente jerárquico (submetas + A*) e identificar con ablaciones qué
   componentes son necesarios.
4. Estudiar la observabilidad parcial del mapeo botón→reja con agentes basados en
   creencias.
5. Integrar un LLM (Claude) como planificador de alto nivel y compararlo con el
   agente jerárquico y con un LLM que mueve directamente al jugador.

## 2. Punto de partida (repo original)

Pipeline: captura de pantalla (Selenium) → reconocimiento de sprites por SSIM →
matriz ASCII → modelo de estados (`app/logic/game`) → búsqueda → teclas (pyautogui).

Hallazgos al auditarlo:

- **El "A\*" del original es en realidad Greedy Best-First**: `+ current.depth()`
  está comentado en `graph_search.py`, y la heurística (pesos 1.5/2/3/1/0.5) no es
  admisible. Las soluciones no son óptimas.
- Resuelve 9 de 14 niveles sin botones múltiples (falla en 6, 10, 11, 12 y 15 a
  los 60 s).
- En los niveles con varios botones (8, 9, 14, 17, 18 y 19) descubría el mapeo
  botón→reja sondeando cada botón y refrescando el navegador.
- Bug del modelo: al empujar una roca que está sobre un diamante hacia un hoyo, el
  diamante no se recoge (la rama `hoyo` de `mover_jugador` no lo revisa). Se
  detectó con la validación cruzada (nivel 12, paso 15).
- Bug de portabilidad: `os.listdir` sin ordenar al cargar sprites (en macOS el
  índice del sprite puede quedar mal). Corregido.

## 3. Lo que se construyó (`lab/` y `experiments/`)

| Módulo | Qué hace |
|---|---|
| `lab/levels.py` | Extrae los 20 niveles de las capturas con el pipeline de visión original → `data/levels.json` |
| `lab/env.py` | Entorno inmutable y rápido (~200k nodos/s), mismas reglas; botones como placas de presión |
| `lab/validate.py` | Reproduce cada plan del entorno nuevo en el `GameState` original paso a paso |
| `lab/heuristics.py` | Distancias en el problema relajado, heurística admisible y port fiel de la heurística original |
| `lab/search.py` | BFS, A*, Weighted A*, Greedy instrumentados (nodos, tiempo, estado) |
| `lab/button_mapping.py` | Infiere el mapeo botón→reja: qué permutaciones dejan el nivel resoluble |
| `lab/hierarchical.py` | Agente jerárquico: submetas + A*, protección de botones, mínimo compromiso con hoyos, detección de callejones sin salida, vuelta atrás, portafolio |
| `lab/explorer.py` | Agentes con estado de creencia para el mapeo botón→reja (oráculo, sondear y reiniciar, descartar irresolubles, optimista) |
| `lab/llm_agent.py` | Agentes Claude: planificador de submetas (neuro-simbólico) y control directo |
| `lab/mock_client.py` | Cliente simulado para probar el bucle agéntico sin API |
| `experiments/run_benchmark.py` | Experimentos clásicos → `results/search.csv`, `ablation.csv`, `exploration.csv` |
| `experiments/run_llm.py` | Experimentos LLM → `results/llm.csv` + trazas de decisiones |
| `experiments/make_figures.py` | Tablas (`results/tables.md`) y figuras del artículo |
| `experiments/make_clips.py` | Clips MP4/GIF del nivel 14 para el video (`results/clips/`), re-ejecutando las trazas sin API |

### Decisiones metodológicas (para justificar en el artículo)

- **Entorno offline**: el juego en el navegador hace imposibles los experimentos
  repetibles (tiempos de carga, ventanas, captura). Se reutiliza la visión del
  original solo para extraer los niveles y se valida la equivalencia del modelo.
- **Mismo presupuesto para todos**: 60 s y 2M nodos por corrida. Se reportan éxito,
  longitud de la solución, nodos expandidos y tiempo.
- **Óptimo de referencia**: BFS/A* (heurística admisible) cuando resuelven; el
  exceso sobre el óptimo mide la calidad de las soluciones subóptimas.
- **Heurística admisible**: max sobre diamantes de dist(jugador, d) + dist(d, meta)
  en el grafo relajado (solo paredes y lava bloquean). Es admisible porque el
  problema relajado tiene menos restricciones.
- **Botones = placas de presión**: la reja está abierta mientras haya jugador o roca
  sobre el botón. El original no cerraba la reja cuando una roca salía del botón.
- **Mapeo botón→reja ambiguo** (17, 18 y 19): se evalúa cada estrategia tomando
  como mundo real cada hipótesis resoluble y se promedia. Los niveles 18 y 19
  quedan fuera del benchmark de observabilidad completa.

## 4. Hallazgos (benchmark clásico completo)

Presupuesto por corrida: 60 s y 2M nodos. Son 18 niveles con mapeo botón→reja
conocido o inferido (los 18 y 19 son ambiguos y van en el experimento de
exploración). Tablas en `results/tables.md` y figuras en `results/figures/`.

**Tabla 1 (búsqueda vs. agentes)**

| Algoritmo | Resueltos | Exceso sobre el óptimo |
|---|---|---|
| BFS | 11/18 | 0 % |
| A* (h admisible) | 13/18 | 0 % |
| WA* w=2 / w=5 | 14/18 | 0.8 % / 5.1 % |
| Greedy + h original (el agente del repo) | 16/18 | 22.2 % |
| Greedy + h admisible | 15/18 | 20.1 % |
| Jerárquico (submetas + A*) | 17/18 | 12.3 % |
| Portafolio (jerárquico → WA*) | **18/18** | 12.3 % |

1. **Validación del entorno**: el port de la heurística original reproduce
   *exactamente* las longitudes de solución del agente original (22, 34, 73, 63,
   53, 46, 82, 160). Los planes del entorno nuevo son válidos en el modelo
   original en 12 de 13 niveles; la única divergencia se explica por el bug del
   diamante bajo la roca.
2. **El agente original no es óptimo**: sus soluciones son en promedio un 22 % más
   largas que las óptimas, y hasta un 63 % en el nivel 16 (160 vs. 98
   movimientos) o un 37 % en el 13 (82 vs. 60).
3. **Gran parte de los fracasos del original eran de implementación, no de
   algoritmo**: con la misma heurística, el entorno nuevo procesa ~8.8k nodos/s
   frente a ~3.1k del original (copia profunda del mapa en cada movimiento). Con
   60 s, el mismo Greedy pasa de 9 a 12 de los 14 niveles comparables (los
   que no tienen botones múltiples); solo siguen fallando el 10 y el 15.
4. **La búsqueda óptima no escala**: BFS y A* agotan los 2M nodos en los niveles
   con muchas rocas y hoyos (6, 10, 11, 17 y 20), porque el espacio de estados
   crece combinatoriamente con las posiciones de las rocas. El orden de
   eficiencia en nodos (mediana) es BFS 262k > A* 35k > WA*2 8.7k > WA*5 5.1k >
   Greedy 2.8k, que es el compromiso clásico entre optimalidad y costo.
5. **El agente jerárquico domina en cobertura y costo**: resuelve 17 de 18
   niveles, con una mediana de 23 llamadas a A* y alrededor de 1 s por nivel, y
   es el *único* que resuelve el nivel 10. Sus soluciones están un 12 % por
   encima del óptimo, que es el precio de descomponer el problema.
6. **Complementariedad**: el nivel 11 exige reacomodar rocas varias veces. El
   jerárquico falla ahí, pero Greedy y WA* lo resuelven. El portafolio cubre los
   18 niveles.

**Ablación (Tabla 2 y Fig. 3)**: tres fallas clásicas de la descomposición por
submetas aparecieron durante el desarrollo, y cada una tiene un componente que
la corrige.

| Variante | Resueltos | Comentario |
|---|---|---|
| Agente completo | 17 | |
| Sin vuelta atrás | **7** | comprometerse con la submeta más cercana es fatal con trampas y rocas |
| Sin elegir la roca concreta | 15 | pierde 14 y 15: hay que decidir *qué* recurso usar |
| Sin proteger botones | 16 | pierde 14: *clobbering*, el plan para "abrir puerta" sacaba la roca de un botón |
| Sin detectar callejones | 17 | igual cobertura, pero 2.3-3.5× más llamadas a A* en los niveles 13 y 17 |

Además, el **mínimo compromiso con hoyos** (no gastar rocas en hoyos ajenos a la
submeta salvo que no haya alternativa) fue necesario para el nivel 14: sin él, el
plan óptimo para "recoger un diamante" tiraba al hoyo la única roca libre.

**Exploración bajo observabilidad parcial (Tabla 3 y Fig. 4)**: movimientos
extra sobre un oráculo que conoce el mapeo y número de reinicios, promediados
sobre todos los mundos posibles.

- *Razonar antes de actuar*: descartar las hipótesis bajo las cuales el nivel no
  tiene solución deja una sola en los niveles 8 y 9 (cero exploración, frente a
  +21 movimientos y 2 reinicios con la estrategia del original en el 9) y reduce
  el nivel 14 de 24 hipótesis a 2.
- *Optimista + replanificar* es la mejor en 14 y 17 (+0 y +7.4 movimientos, casi
  sin reinicios), pero la peor en 19 (+25.5): comprometerse con una hipótesis
  equivocada sale caro cuando refutarla exige avanzar mucho. Ninguna estrategia
  domina en todos los niveles, lo que da pie a discutir el valor de la
  información (sondear) frente a la explotación (actuar con la mejor hipótesis).

**Agentes LLM (Tablas 4-5 y Fig. 5)**: Claude Sonnet 5.5, effort medium, los 18
niveles de observabilidad completa × 3 repeticiones × 2 agentes = 108 episodios
(incluye el piloto como repetición 0). Costo total US$15.00.

| Agente | Resueltos | Exceso medio sobre el óptimo¹ | Episodios óptimos¹ | Desv. est. entre repeticiones | Costo / episodio | Tiempo / episodio |
|---|---|---|---|---|---|---|
| Greedy original | 16/18 | 22.2 % | – | 0 (determinista) | 0 | ~s |
| Jerárquico | 17/18 | 12.3 % | – | 0 (determinista) | 0 | ~1 s |
| WA* w=2 | 14/18 | 0.8 % | – | 0 (determinista) | 0 | hasta 60 s |
| **LLM planner + A*** | **54/54** | 10.5 % | 18/39 | 3.3 movimientos | US$0.16 | ~71 s |
| **LLM directo** | **54/54** | 9.2 % | 10/39 | 7.2 movimientos | US$0.12 | ~66 s |

¹ Sobre los 13 niveles donde A*/BFS terminan (óptimo conocido).

Longitud media de la solución por nivel en `results/tables.md` (Tabla 5).
La Fig. 5 muestra el exceso de cada agente sobre la mejor solución conocida
(de cualquier agente).

- **Ambos agentes LLM resolvieron los 108 episodios**, incluido el nivel 11, que
  el agente jerárquico no resuelve. El planner usa *el mismo* ejecutor A* y las
  mismas submetas que el jerárquico; solo cambia quién elige el orden. Ningún
  agente clásico individual resuelve los 18 niveles (solo el portafolio
  jerárquico + WA*).
- **Calidad comparable o mejor que los clásicos que escalan**: ~10 % de exceso
  sobre el óptimo, frente a 12 % del jerárquico y 22 % del agente original. Solo
  WA* w=2 es más corto (0.8 %), pero resuelve 14 de 18 niveles.
- **Nuevas mejores soluciones conocidas**: el LLM directo encontró las
  soluciones más cortas de todos los agentes en los niveles 6 (89 frente a 121
  del Greedy), 17 (92 frente a 96) y 20 (85 frente a 109). En esos tres niveles
  A* y BFS no terminan.
- **Ningún LLM domina al otro**: el planner es mejor en los niveles 10, 12, 15 y
  17; el directo en 6, 9, 11, 13 y 16. El directo tiene más varianza (desv. est.
  7.2 movimientos frente a 3.3), con los mejores y también los peores episodios
  (nivel 10: 97 de media frente a 64 del planner). Delegar la ejecución en A*
  hace al agente más *consistente*; razonar movimiento a movimiento a veces
  encuentra rutas que la descomposición en submetas no puede expresar.
- **Retroceso dirigido frente a retroceso ciego**: el planner deshizo 141
  submetas en total, concentradas en los niveles 14 (29), 15 (34), 20 (22) y 11
  (18), los de recursos que se consumen. En el nivel 14 diagnostica el error
  (*"Sin roca para el botón (7,8): hay que rehacer desde antes de rellenar el
  hoyo"*) y retrocede justo hasta esa decisión; el jerárquico necesitó 268
  retrocesos cronológicos en el mismo nivel. Es un buen ejemplo cualitativo para
  el artículo y el video.
- **Validación**: los 96 planes guardados (todo salvo el piloto inicial) se
  reprodujeron en el entorno nuevo *y* en el `GameState` original del repo, y
  los 96 son válidos. Los 6 planes del directo en el piloto también se validaron.
- **Costo**: ~US$0.14 y ~70 s por episodio (máximo 549 s), frente a ~1 s y costo
  nulo del jerárquico. El directo usa ~3× menos turnos (5 frente a 17.5) porque
  escribe secuencias largas de movimientos, pero razona más por turno.

**Salvedades (importantes para el pensamiento crítico):**
- n = 3 por nivel: alcanza para ver la varianza, pero no para pruebas de
  significancia finas entre los dos LLM. Un solo modelo (Sonnet 5.5) y un solo
  nivel de esfuerzo.
- El agente "directo" no está del todo solo: recibe del simulador las
  advertencias de callejón sin salida (nuestro detector) y el aviso de
  movimiento inválido (54 en total, ~1 por episodio). Es una forma de
  retroalimentación simbólica, y el directo sin ella probablemente rendiría
  menos.
- La comparación de costo es asimétrica: los clásicos corren en local, el LLM
  usa la API (tokens y latencia de red).
- Posible contaminación: los niveles son de un juego comercial. La
  representación ASCII es propia, pero no se puede descartar que el modelo haya
  visto soluciones del juego.
- Mezcla de idiomas: a veces el razonamiento del LLM pasa al inglés. No afecta
  los resultados.

## 5. Pendiente

### Desarrollo
- [x] Piloto LLM con Sonnet 5.5 (6 niveles, US$1.50).
- [x] Experimento LLM completo: 18 niveles × 3 repeticiones × 2 agentes,
  108/108 resueltos, US$15.00 en total (incluido el piloto).
- [ ] (Opcional) Comparar con Opus 5.5 en 2-3 niveles difíciles para ver si un
  modelo más capaz cambia la conclusión.
- [ ] (Opcional) Ejecutar en el juego real los planes del mejor agente para
  validar end-to-end (`main.py` con el plan precomputado).

### Artículo y video
- [x] Artículo en LaTeX (IEEEtran, 4 páginas): `paper/articulo.tex` + `paper/referencias.bib`.
  Compilar con `cd paper && latexmk -pdf articulo.tex`. Usa las figuras de
  `results/figures/` (fig0, fig1, fig4 y fig5). Referencia base: Russell y Norvig, AIMA,
  4.ª ed. global; 15 referencias complementarias verificadas.
- [x] Guion del video v2 (≤ 5 min, ~630 palabras, 4:48 estimados), sincronizado
  diapositiva por diapositiva con tiempos, qué señalar y cuándo pasar:
  `docs/GUION_VIDEO.md`. La v1 está en `docs/archivo/`.
- [x] Diapositivas Beamer v2 (13 páginas, una por sección del guion, con el texto
  narrado y su tramo de tiempo en `\note`): `presentacion/latex/slides.tex`.
  Las versiones anteriores (Beamer v1 y HTML v0) están en `presentacion/archivo/`.
  Detalles en `presentacion/README.md`.
- [ ] Completar autores y afiliación en `paper/articulo.tex` (marcado con TODO)
  y en la portada y el cierre de `slides.tex` si el video es en grupo.
- [ ] Ensayar con cronómetro y grabar el video.

## 6. Cómo reproducir

```bash
cd DiamondRushAgent
uv venv --python 3.12 .venv && uv pip install --python .venv -r requirements-lab.txt
.venv/bin/python -m lab.levels            # extrae niveles de las capturas
.venv/bin/python -m lab.button_mapping    # infiere mapeos botón→reja
.venv/bin/python -m lab.validate          # valida el entorno contra el original
.venv/bin/python -m experiments.run_benchmark --exp all --time-limit 60
# agentes LLM (requiere `ant auth login` o ANTHROPIC_API_KEY; ~US$15)
.venv/bin/python -m experiments.run_llm --agents planner direct \
    --levels 1-17 20 --reps 3 --model claude-sonnet-5-5 --max-cost 20 --yes
.venv/bin/python -m experiments.make_figures
.venv/bin/python -m experiments.make_clips   # clips del video (requiere ffmpeg)
.venv/bin/python -m experiments.demo --level 14 --agent hier   # demo animada en la terminal
```
