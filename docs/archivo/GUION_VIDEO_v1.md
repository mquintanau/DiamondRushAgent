# Guion del video (≤ 5 min) · versión 1 (archivada)

> Reemplazada por [`../GUION_VIDEO.md`](../GUION_VIDEO.md), que está sincronizada con las
> diapositivas actuales. Las referencias a figuras de esta versión apuntan a
> `results/figures/` y a la numeración del artículo de entonces.

Narración de unas 700 palabras, a unas 140 palabras por minuto: 4:45 con pausas.
Cada bloque indica el tiempo, qué se ve en pantalla y qué se dice. Las figuras
están en `results/figures/` y el artículo en `paper/articulo.pdf`.

---

## 1. Gancho (0:00 – 0:25)

**En pantalla:** el nivel 14 (`fig0_nivel14.png`), primero la parte gráfica y
luego la versión ASCII. Opcional: de fondo, los primeros segundos de
`results/clips/L14_carrera.mp4` en silencio.

> Este es un nivel de *Diamond Rush*. Hay que recoger nueve diamantes y llegar a
> la salida. Parece fácil, pero cada roca que tiras a un hoyo se pierde para
> siempre, y la que tiraste hace treinta movimientos puede ser justo la que
> necesitabas para abrir una reja. ¿Qué tipo de agente resuelve mejor esto: uno
> que busca, uno que descompone el problema, o un modelo de lenguaje?

## 2. Problema y pregunta (0:25 – 1:00)

**En pantalla:** una lista de elementos (trampas, rocas y hoyos, llaves y
puertas, botones y rejas) con el ícono de cada uno de la figura.

> En términos del libro de Russell y Norvig, es un problema de búsqueda: estados,
> cuatro acciones y una prueba de meta. Lo difícil son los recursos
> irreversibles: trampas que se cierran, rocas que se consumen, llaves de un solo
> uso y botones que abren una reja solo mientras algo los presiona. Los
> rompecabezas de este tipo, como Sokoban, son PSPACE-completos. Nuestra pregunta
> es qué agente funciona mejor y qué aporta realmente un LLM cuando lo combinamos
> con búsqueda clásica.

## 3. Punto de partida: auditar el agente original (1:00 – 1:35)

**En pantalla:** el repositorio original y la línea `+ current.depth()` comentada.
Después, la fila "Greedy + h original" de la Fig. 1.

> Partimos de un agente público que juega en el navegador: captura la pantalla,
> reconoce las piezas y ejecuta lo que llama A*. Al auditarlo encontramos que el
> costo acumulado está comentado y que la heurística no es admisible, así que en
> realidad es una búsqueda voraz. Sus soluciones son en promedio un 22 % más
> largas que las óptimas, y hasta un 63 % en un nivel.

## 4. Metodología (1:35 – 2:25)

**En pantalla:** un diagrama simple con cinco cajas: entorno → búsqueda →
jerárquico → creencias → LLM. Puede ser una diapositiva.

> Primero construimos un entorno propio, sin interfaz, y lo validamos
> reproduciendo cada plan en el modelo del agente original. Sobre él comparamos
> BFS, A* con una heurística admisible sacada de un problema relajado, A*
> ponderado y búsqueda voraz, todos con 60 segundos y dos millones de nodos.
> Después diseñamos un agente jerárquico: elige submetas, como recoger un
> diamante o poner una roca en un botón, y resuelve cada una con A*. Para la parte
> que el agente no ve, qué botón abre qué reja, usamos un estado de creencia.
> Finalmente probamos dos agentes con Claude Sonnet 5.5: uno elige submetas que A*
> ejecuta y el otro mueve al jugador directamente.

## 5. Resultados (2:25 – 4:05)

**2:25 – 2:55, en pantalla:** Fig. 1 (matriz de éxito). Resaltar las columnas
6, 10, 11, 17 y 20. Si sobra tiempo, cerrar con el final de
`L14_carrera.mp4` (los cuatro agentes llegan a la meta con 85, 87, 93 y 93
movimientos).

> La búsqueda óptima no escala: BFS y A* se quedan sin presupuesto en los niveles
> con muchas rocas, porque las configuraciones crecen combinatoriamente. El agente
> jerárquico resuelve 17 de 18 niveles en alrededor de un segundo cada uno, con
> soluciones un 12 % más largas que las óptimas.

**2:55 – 3:15, en pantalla:** la ablación (Tabla 2 o Fig. 3 del repositorio).

> Las ablaciones muestran que la descomposición tiene trampas clásicas. Sin vuelta
> atrás, el agente pasa de 17 a 7 niveles. Y sin proteger los botones, el plan de
> una submeta deshace lo que logró otra.

**3:15 – 3:30, en pantalla:** Fig. 3 del artículo (exploración).

> Cuando el agente no conoce los botones, razonar antes de actuar paga:
> descartar las hipótesis sin solución elimina toda la exploración en dos
> niveles. Pero ninguna estrategia gana en todos.

**3:30 – 4:05, en pantalla:** Fig. 4 del artículo (LLM frente a clásicos).
Después, `results/clips/L14_llm_planificador.mp4` desde el segundo 16: a los
18 s aparece el primer DESHACER con la cita del modelo (queda 3 s en pantalla)
y el rebobinado hasta antes de rellenar el hoyo. Acelerar a 2x el resto, o
cortar al final (87 movimientos, 9 submetas deshechas).

> Los dos agentes LLM resolvieron los 108 episodios, incluido el nivel donde falla
> el jerárquico, con soluciones de calidad comparable y, en tres niveles, las más
> cortas que encontró cualquier agente. Lo más interesante está en las trazas: en
> el nivel 14 el LLM gasta una roca que luego necesita, lo diagnostica, "sin roca
> para el botón, hay que rehacer desde antes de rellenar el hoyo", y retrocede
> justo hasta esa decisión. El agente jerárquico necesitó 268 retrocesos a ciegas.

## 6. Pensamiento crítico (4:05 – 4:40)

**En pantalla:** una lista de limitaciones.

> Esto no contradice la evidencia de que los LLM planifican mal por sí solos. En
> nuestro diseño, el simulador y A* hacen de verificadores: rechazan los movimientos
> inválidos y avisan de los callejones sin salida. Además, son solo tres
> repeticiones con un único modelo, los niveles vienen de un juego comercial que
> el modelo pudo haber visto, y cada episodio cuesta unos catorce centavos de dólar
> y un minuto, frente a un segundo y costo cero del agente jerárquico.

## 7. Cierre (4:40 – 4:55)

**En pantalla:** el título del artículo y una frase de conclusión.

> En resumen: la búsqueda óptima marca la calidad, pero no escala; descomponer
> escala si se cuidan las interacciones entre submetas, y el LLM rinde más como
> planificador verificado que como sustituto de la búsqueda. Gracias.

---

## Notas de producción

- **Grabación:** voz en off sobre las diapositivas y figuras. Si se graba la cara,
  hacerlo solo en el gancho y el cierre.
- **Material para mostrar:**
  - figuras PNG de `results/figures/`;
  - clips del nivel 14 en `results/clips/` (MP4 1920x1080 para editar y GIF de
    960 px para diapositivas). Se regeneran con `python -m experiments.make_clips`
    sin llamar a la API:
    - `L14_carrera` (21 s): A*, LLM planificador, jerárquico y LLM directo en
      paralelo, movimiento a movimiento;
    - `L14_llm_planificador` (51 s): el episodio piloto (`_r0`) citado en el
      artículo, con la submeta elegida, la razón del modelo y los 9 deshacer;
    - `L14_jerarquico` (27 s): las 14 submetas del agente jerárquico;
    - `L14_llm_directo` (30 s): las 7 llamadas `mover`, incluido un reinicio;
  - traza del nivel 14 en `results/llm_traces/claude-sonnet-5-5_llm_planner_L14_r0.json`
    (la del artículo). La `_r1` repite el mismo error y el mismo diagnóstico:
    "La roca de (10,7) debía ir al botón (7,8), no al hoyo; retrocedo";
  - línea 59 de `app/logic/graph_search.py` (`#+ current.depth() Greedy`).
- **Ritmo:** si se pasa de 5 min, recortar primero el bloque de exploración
  (3:15 – 3:30), que es el menos central para la pregunta.
- **Coherencia con el artículo:** los números del video son los del artículo:
  22 %, 17/18, 12 %, 7 niveles sin vuelta atrás, 108 episodios, 268 retrocesos
  y US$0.14.
