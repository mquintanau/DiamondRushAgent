# ¿Buscar, descomponer o preguntarle a un LLM? Agentes para *Diamond Rush*

Proyecto final de Introducción a la Inteligencia Artificial (2026-II). Parte del
repositorio [jumedinaca/DiamondRushAgent](https://github.com/jumedinaca/DiamondRushAgent),
un agente que juega *Diamond Rush* en el navegador (captura de pantalla →
reconocimiento de sprites → mapa ASCII → búsqueda → teclas), y lo extiende con
un entorno reproducible y una familia de agentes para comparar.

**Pregunta:** en un rompecabezas donde los recursos se gastan (rocas que tapan
hoyos, llaves de un solo uso, trampas que se cierran, rejas que solo abren
mientras algo pisa su botón), ¿qué agente funciona mejor: la búsqueda clásica,
un agente jerárquico basado en submetas o un LLM (Claude Sonnet 5.5) que elige
submetas y delega los movimientos en A*?

## Resultados en una tabla

18 niveles con el mapeo botón→reja conocido; 60 s y 2 millones de nodos por
nivel; los agentes LLM con 3 repeticiones por nivel.

| Agente | Niveles resueltos | Movimientos de más sobre el óptimo¹ | Tiempo por nivel |
|---|---:|---:|---:|
| BFS | 11/18 | 0 % | 1,0 s |
| A* (heurística admisible) | 13/18 | 0 % | 3,0 s |
| A* ponderado (w = 2) | 14/18 | 0,8 % | 3,2 s |
| Voraz (el agente original) | 16/18 | 22 % | 5,3 s |
| Jerárquico (submetas + A*) | 17/18 | 12 % | 1,2 s |
| LLM planificador + A* | 18/18 (54/54 episodios) | 10,5 % | 71 s · US$0,16 |
| LLM directo | 18/18 (54/54 episodios) | 9,2 % | 66 s · US$0,12 |

¹ Promedio en los 13 niveles donde A* o BFS terminan.

- La búsqueda óptima no escala: en los niveles con muchas rocas agota el presupuesto.
- El agente jerárquico escala, pero sin vuelta atrás cae de 17 a 7 niveles.
- El LLM resolvió todo, y en las trazas se ve que diagnostica sus errores y
  retrocede hasta la decisión equivocada. Aun así, depende de A* y del simulador
  como verificadores y tarda unas 60 veces más por nivel.

El detalle (decisiones, ablaciones, observabilidad parcial, salvedades) está en
[`docs/PROYECTO.md`](docs/PROYECTO.md) y en el artículo.

## Entregables

| Entregable | Archivo | Estado |
|---|---|---|
| Artículo (IEEEtran, 4 páginas) | [`paper/articulo.pdf`](paper/articulo.pdf) · fuente `paper/articulo.tex` | listo; faltan autores (TODO en el `.tex`) |
| Diapositivas del video | [`presentacion/latex/slides.pdf`](presentacion/latex/slides.pdf) · fuente `slides.tex` | listas |
| Guion del video (≤ 5 min) | [`docs/GUION_VIDEO.md`](docs/GUION_VIDEO.md) | listo, sincronizado con las diapositivas |
| Video | – | por grabar |

## Estructura del repositorio

```
DiamondRushAgent/
├── main.py, play_on_console.py   agente original (navegador / consola)
├── app/                          código original: visión, modelo del juego, búsqueda
├── assets/                       sprites y capturas de los 20 niveles
├── data/levels.json              los 20 niveles en texto (lo genera lab.levels)
├── lab/                          entorno headless y agentes nuevos
│   ├── env.py                    simulador inmutable y rápido (mismas reglas que app/)
│   ├── levels.py                 extrae los niveles de las capturas
│   ├── validate.py               reproduce cada plan en el modelo original
│   ├── heuristics.py             heurística admisible y port de la original
│   ├── search.py                 BFS, A*, A* ponderado y voraz instrumentados
│   ├── hierarchical.py           agente jerárquico (submetas + A* + vuelta atrás)
│   ├── button_mapping.py         infiere qué botón abre qué reja
│   ├── explorer.py               agentes con estado de creencia (botones ocultos)
│   ├── llm_agent.py              agentes Claude: planificador y directo
│   └── mock_client.py            cliente falso para probar sin API
├── experiments/                  experimentos, tablas, figuras, clips y demo
├── results/                      CSV, tables.md, figuras, trazas LLM y clips
├── paper/                        artículo en LaTeX y bibliografía
├── presentacion/                 diapositivas (ver presentacion/README.md)
│   ├── latex/                    slides.tex y tablero.tex (versión actual)
│   ├── assets/                   captura, figuras y clips usados en las diapositivas
│   └── archivo/                  versiones anteriores (Beamer v1, HTML v0)
└── docs/
    ├── PROYECTO.md               bitácora: decisiones, hallazgos y salvedades
    ├── GUION_VIDEO.md            guion definitivo, diapositiva por diapositiva
    └── archivo/                  guion v1
```

## Cómo reproducir

Requisitos: Python 3.12 y [uv](https://docs.astral.sh/uv/). Para los clips,
ffmpeg. Para los PDF, TeX Live (LuaLaTeX para las diapositivas).

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv -r requirements-lab.txt
```

Experimentos clásicos (sin costo; `--workers` controla los procesos en paralelo):

```bash
.venv/bin/python -m lab.levels            # niveles desde las capturas → data/levels.json
.venv/bin/python -m lab.button_mapping    # mapeos botón→reja
.venv/bin/python -m lab.validate          # valida el entorno contra el modelo original
.venv/bin/python -m experiments.run_benchmark --exp all --time-limit 60
```

Agentes LLM (requieren `ant auth login` o `ANTHROPIC_API_KEY` en `.env`; ~US$15):

```bash
.venv/bin/python -m experiments.run_llm --agents planner direct \
    --levels 1-17 20 --reps 3 --model claude-sonnet-5-5 --max-cost 20 --yes
.venv/bin/python -m experiments.run_llm --dry-run --levels 1 --yes   # prueba el bucle con el cliente simulado, sin API
```

Tablas, figuras y clips (no llaman a la API: reutilizan las trazas guardadas):

```bash
.venv/bin/python -m experiments.make_figures   # results/tables.md y results/figures/
.venv/bin/python -m experiments.make_clips     # results/clips/ (requiere ffmpeg)
```

Demo en la terminal:

```bash
.venv/bin/python -m experiments.demo --level 14 --agent hier
.venv/bin/python -m experiments.demo --level 14 --agent llm-planner   # repite la traza guardada
```

PDF:

```bash
cd paper && latexmk -pdf articulo.tex
cd presentacion/latex && latexmk -lualatex slides.tex
```

## Cambios al código original

El agente original sigue funcionando igual. Solo se tocaron tres archivos de `app/utils/`:

- `constants.py`: `pyautogui` se importa solo si hay pantalla, para poder correr
  los experimentos sin interfaz gráfica.
- `image_handler.py`: se quitó la importación de `app.render.window`, que no se
  usaba (solo aparece en un bloque comentado) y obligaba a tener Selenium instalado.
- `sprite_handler.py`: los sprites se cargan en orden (`sorted(os.listdir(...))`).
  En macOS el orden no está garantizado y el índice de cada sprite podía cambiar.

Al auditarlo también encontramos que su "A*" es una búsqueda voraz (el costo del
camino está comentado en `app/logic/graph_search.py`, línea 59) y un error del
modelo al empujar a un hoyo una roca que está sobre un diamante. No se
corrigieron en `app/` para no cambiar el comportamiento original; están
documentados en `docs/PROYECTO.md`.

## Jugar en el navegador (agente original)

```bash
pip install -r requirements.txt
python main.py <nivel> [-not-wait]
```
