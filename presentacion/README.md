# Presentación del video

Diapositivas del video (≤ 5 min). Cada diapositiva corresponde a una sección de
[`../docs/GUION_VIDEO.md`](../docs/GUION_VIDEO.md), y la nota (`\note{…}`) de
cada una lleva el mismo texto narrado y su tramo de tiempo.

## Archivos

| Ruta | Qué es |
|---|---|
| `latex/slides.tex` | Diapositivas actuales (Beamer, 16:9, 13 páginas) |
| `latex/slides.pdf` | PDF compilado |
| `latex/tablero.tex` | El nivel 14 como texto (`\asciiboard`) y como dibujo TikZ (`\tablero`); generado |
| `latex/gen_tablero.py` | Regenera `tablero.tex`: `python gen_tablero.py tablero.tex` |
| `assets/nivel14_juego.png` | Captura original del nivel 14 (copia de `assets/levels/Level 14.png`) |
| `assets/planificador.mp4` | Clip del LLM planificador en el nivel 14 (derivado de `results/clips/L14_llm_planificador.mp4`); 35 s, el primer DESHACER aparece en el segundo 2-3; el guion lo usa sobre la diap. 10 |
| `assets/carrera.mp4` | Copia de `results/clips/L14_carrera.mp4` (opcional en el video) |
| `assets/fig1_exito_por_nivel.png`, `assets/fig4_exploracion.png`, `assets/*_still.png` | Figuras y fotogramas que usan solo las versiones archivadas (`archivo/`) |
| `archivo/slides_v1.tex` | Versión Beamer anterior (papel milimetrado, tinta cobalto) |
| `archivo/slides_v0.html` | Primera versión, en HTML; abrir en el navegador |

`slides.tex` busca las imágenes primero en `../../results/figures/` (de ahí sale
`fig4_exploracion.pdf`, así que se actualiza sola al correr `make_figures`) y
luego en `../assets/` (la captura del nivel 14). Los clips de `assets/` no se
regeneran solos: si se corre `make_clips`, hay que copiarlos de nuevo.

## Compilar

Requiere LuaLaTeX (por `fontspec` y Fira Sans, incluidas en TeX Live):

```bash
cd presentacion/latex && latexmk -lualatex slides.tex
```

Para ver las notas del guion en un segundo monitor, descomentar
`\setbeameroption{show notes on second screen=right}` al inicio de
`slides.tex` y abrir el PDF con pdfpc. Para el PDF final, volver a comentarla.

La versión archivada se compila desde su carpeta (usa `../latex/tablero.tex`):

```bash
cd presentacion/archivo && latexmk -lualatex slides_v1.tex
```

## Diapositivas y guion

| Diap. | Título | Tiempo | Contenido |
|---:|---|---|---|
| 1 | Portada | 0:00–0:03 | título y captura del juego |
| 2 | Nivel 14: una roca, dos usos | 0:03–0:33 | captura con la roca, el hoyo, el botón y la reja marcados |
| 3 | Lo que ve el agente | 0:33–1:00 | tablero en texto, estado/acciones/meta, recursos que se gastan |
| 4 | El agente original dice usar A* | 1:00–1:21 | línea 59 de `graph_search.py`, 22 % sobre el óptimo |
| 5 | ¿Quién decide qué hacer y cómo moverse? | 1:21–2:15 | tabla de agentes (la idea central del video) |
| 6 | La búsqueda óptima no escala; el jerárquico sí | 2:15–2:36 | tabla de resultados sin el LLM |
| 7 | Sin vuelta atrás: de 17 niveles a 7 | 2:36–2:51 | ablación del jerárquico |
| 8 | Si no se sabe qué botón abre qué reja | 2:51–3:07 | exploración con observabilidad parcial (recortable) |
| 9 | Con Claude: 108 de 108 episodios resueltos | 3:07–3:24 | la tabla de la diap. 6 con las filas del LLM |
| 10 | Nivel 14: el LLM encuentra su propio error | 3:24–4:00 | traza real del planificador (turnos 3, 12, 13-20, 21, 33) |
| 11 | Lo que estos resultados no dicen | 4:00–4:28 | limitaciones |
| 12 | Cierre | 4:28–4:48 | conclusión |
| 13 | Referencias | 4:48–4:50 | sin narración |

## Detalles de implementación

- **Diapositivas 6 y 9** usan la misma macro `\tablares`. En la 6 las filas del
  LLM se dibujan con `\phantom` y sin filetes, así que ocupan el mismo lugar y al
  pasar a la 9 parece que aparecen.
- **Diapositiva 2:** las marcas naranjas se ubican con coordenadas normalizadas
  sobre la captura (580 × 872 px, casillas de 58 px). Si se cambia la imagen,
  hay que recalcularlas.
- **Frames cuyo contenido empieza con `{…}`** (5, 6, 9 y 10) llevan un `\relax`
  al inicio; sin él, Beamer toma ese grupo como subtítulo del frame y el
  contenido no aparece.
- **Estilo:** fondo claro, Fira Sans y un solo acento naranja (el de botones y
  rejas en las figuras). Sin etiquetas decorativas ni separadores de sección,
  para que las diapositivas acompañen la narración en vez de repetirla.
