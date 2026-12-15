# Guion del video (≤ 5 min)

Versión definitiva (v2), sincronizada con `presentacion/latex/slides.pdf`: una
sección por diapositiva, en el mismo orden y con la misma numeración. El texto
narrado es idéntico a las notas (`\note{…}`) de `slides.tex`, así que se puede
grabar leyendo las notas en un segundo monitor (pdfpc) o desde este archivo.
La versión anterior del guion está en [`archivo/GUION_VIDEO_v1.md`](archivo/GUION_VIDEO_v1.md).

**La idea que sostiene el video:** todo gira alrededor de un solo nivel, el 14,
y de una sola pregunta para comparar agentes: *¿quién decide qué hacer y quién
decide cómo moverse?* Si el espectador se queda con eso y con la historia de la
roca, entendió el proyecto.

## Mapa de tiempos

Calculado a 140 palabras por minuto, más 1-3 s por diapositiva para cambiar y
señalar. Total: **4:48** (5 s más si se usa el clip de la diapositiva 10).

| Diap. | Título en pantalla | Entra | Sale | Palabras | Bloque |
|---:|---|---:|---:|---:|---|
| 1 | ¿Buscar, descomponer o preguntarle a un LLM? | 0:00 | 0:03 | – | portada |
| 2 | Nivel 14: una roca, dos usos | 0:03 | 0:33 | 64 | gancho |
| 3 | Lo que ve el agente | 0:33 | 1:00 | 61 | problema |
| 4 | El agente original dice usar A* | 1:00 | 1:21 | 46 | punto de partida |
| 5 | ¿Quién decide qué hacer y cómo moverse? | 1:21 | 2:15 | 119 | metodología |
| 6 | La búsqueda óptima no escala; el jerárquico sí | 2:15 | 2:36 | 46 | resultados |
| 7 | Sin vuelta atrás: de 17 niveles a 7 | 2:36 | 2:51 | 33 | resultados |
| 8 | Si no se sabe qué botón abre qué reja | 2:51 | 3:07 | 36 | resultados (recortable) |
| 9 | Con Claude: 108 de 108 episodios resueltos | 3:07 | 3:24 | 38 | resultados LLM |
| 10 | Nivel 14: el LLM encuentra su propio error | 3:24 | 4:00 | 80 | resultados LLM |
| 11 | Lo que estos resultados no dicen | 4:00 | 4:28 | 63 | pensamiento crítico |
| 12 | (cierre) | 4:28 | 4:48 | 42 | conclusión |
| 13 | Referencias | 4:48 | 4:50 | – | sin narración |

Cómo leer cada sección: **Señalar** dice qué marcar con el cursor y en qué
frase; **Pasar** dice con qué palabras termina la diapositiva (ahí se avanza).

---

## Diapositiva 1 · Portada (0:00 – 0:03)

**En pantalla:** título, autor y la captura del nivel 14.
**Narración:** ninguna. 2-3 s en silencio, o decir solo el título.
**Pasar:** a los 3 s.

## Diapositiva 2 · Nivel 14: una roca, dos usos (0:03 – 0:33)

**En pantalla:** captura del juego con la roca, el hoyo, el botón y la reja
marcados en naranja; a la derecha, tres frases cortas.

**Señalar:** "esta roca" → círculo de abajo (la roca); "a este hoyo" → círculo
de la izquierda; "este botón" → círculo de la derecha; "que abre una reja" →
seguir la flecha punteada hasta la reja de arriba a la izquierda.

> Este es el nivel 14 de *Diamond Rush*: nueve diamantes y una salida.
> Fíjense en esta roca. Si la empujo a este hoyo, lo tapo y se abre un paso.
> Pero unos cuarenta movimientos después necesito una roca sobre este botón,
> que abre una reja, y ya no queda ninguna. Una decisión del principio arruina
> el final, y lo único que queda es reiniciar.

**Pasar:** después de "…lo único que queda es reiniciar."

## Diapositiva 3 · Lo que ve el agente (0:33 – 1:00)

**En pantalla:** el mismo nivel en texto (lo que recibe el agente), la tabla
estado / acciones / meta y la lista "Lo que se gasta".

**Señalar:** "un estado, cuatro acciones y una meta" → la tabla de la derecha;
"lo ve así, como texto" → el tablero ASCII; "casi todo se gasta" → la lista.

> Para un agente es un problema de búsqueda, como en Russell y Norvig: un
> estado, cuatro acciones y una meta. El agente ve el tablero así, como texto.
> Lo difícil es que casi todo se gasta: las rocas, las llaves, las trampas que
> se cierran. Y cada roca que se mueve multiplica los estados posibles; Sokoban,
> un juego parecido, es PSPACE-completo.

**Pasar:** después de "…es PSPACE-completo."

## Diapositiva 4 · El agente original dice usar A* (1:00 – 1:21)

**En pantalla:** la línea 59 de `app/logic/graph_search.py` con
`#+ current.depth()` resaltado; debajo, la explicación y el 22 %.

**Señalar:** "el costo del camino está comentado" → el resaltado naranja;
"22 %" → la cifra en naranja.

> Partimos de un agente público que juega en el navegador. Dice usar A*, pero
> el costo del camino está comentado en el código, y la heurística no es
> admisible: en realidad es una búsqueda voraz. Sus caminos son un 22 % más
> largos que los óptimos.

**Pasar:** después de "…más largos que los óptimos."

## Diapositiva 5 · ¿Quién decide qué hacer y cómo moverse? (1:21 – 2:15)

**En pantalla:** tabla con tres columnas (agente / qué hacer / cómo moverse);
las celdas donde decide Claude están en naranja claro. Es la diapositiva más
larga: el cursor va bajando fila por fila.

> Construimos un simulador propio para repetir experimentos, y validamos cada
> plan en el modelo del agente original. Los agentes que comparamos se
> diferencian en quién decide qué hacer y quién decide cómo moverse.

**Señalar:** los encabezados "Qué hacer" y "Cómo moverse".

> BFS y A* buscan de una vez toda la secuencia de movimientos. Nuestro agente
> jerárquico separa las dos cosas: escoge una submeta, como "poner esta roca en
> ese botón", y A* calcula los movimientos. Si la submeta deja el nivel sin
> salida, vuelve atrás.

**Señalar:** fila "BFS, A*, A* ponderado" y luego fila "Jerárquico".

> Después le dimos ese mismo menú de submetas a Claude Sonnet 5.5: el modelo
> elige la submeta, explica por qué, y A* la ejecuta. En otra variante, Claude
> escribe los movimientos y el simulador solo le avisa si uno no es válido.

**Señalar:** fila "LLM planificador" y luego fila "LLM directo".
**Pasar:** después de "…si uno no es válido."

## Diapositiva 6 · La búsqueda óptima no escala; el jerárquico sí (2:15 – 2:36)

**En pantalla:** tabla de resultados de los agentes clásicos. Las dos últimas
filas están reservadas (en blanco): ahí aparecerá el LLM en la diapositiva 9.

**Señalar:** fila "A*" (13) y luego fila "Jerárquico" (17, 12 %, 1,2 s).

> Con 60 segundos y dos millones de nodos por nivel, A* encuentra el óptimo
> solo en 13 de 18 niveles: en los que tienen muchas rocas se queda sin
> presupuesto. El jerárquico resuelve 17, en un segundo cada uno, con caminos un
> 12 % más largos.

**Pasar:** después de "…un 12 % más largos."

## Diapositiva 7 · Sin vuelta atrás: de 17 niveles a 7 (2:36 – 2:51)

**En pantalla:** barras de la ablación; la de "Sin vuelta atrás" en naranja.

**Señalar:** barra "Agente completo" (17) y barra naranja (7).

> Lo que más pesa en el jerárquico es poder volver atrás. Sin eso pasa de 17
> niveles a 7: es el error del nivel 14, gastar la roca equivocada y no poder
> corregirlo.

**Pasar:** después de "…no poder corregirlo."

## Diapositiva 8 · Si no se sabe qué botón abre qué reja (2:51 – 3:07)

**En pantalla:** gráfica de exploración (movimientos extra por nivel y
estrategia) y dos frases a la derecha.

**Señalar:** "niveles 8 y 9" → los grupos 8 y 9 de la gráfica (barras en
cero); "ninguna ganó en todos" → la barra verde alta del nivel 19.

> Cuando el agente no sabe qué botón abre qué reja, conviene pensar antes de
> probar: si descartamos las combinaciones sin solución, en los niveles 8 y 9
> queda una sola. Pero ninguna estrategia ganó en todos.

**Pasar:** después de "…ninguna estrategia ganó en todos."
**Si falta tiempo:** saltar esta diapositiva y decir al final de la 7: "En el
artículo también estudiamos el caso de botones desconocidos." (ahorra ~15 s).

## Diapositiva 9 · Con Claude: 108 de 108 episodios resueltos (3:07 – 3:24)

**En pantalla:** la misma tabla de la diapositiva 6, ahora con las dos filas
del LLM resaltadas. Al cambiar de diapositiva parece que las filas aparecen.

**Señalar:** columna "18 (54 de 54)" y luego 10,5 % / 9,2 % frente al 12 % del
jerárquico.

> Las dos variantes con Claude resolvieron los 18 niveles en las tres
> repeticiones: 108 de 108 episodios, incluido el que falla el jerárquico. Sus
> caminos quedaron un 10 % por encima del óptimo, algo mejor que el jerárquico.

**Pasar:** después de "…algo mejor que el jerárquico."

## Diapositiva 10 · Nivel 14: el LLM encuentra su propio error (3:24 – 4:00)

**En pantalla:** la traza real del planificador en cinco filas (movimiento,
turno y acción, razón que escribe el modelo); la fila del movimiento 51 está
resaltada.

**Señalar:** "al principio… tapa el hoyo" → fila del movimiento 12; "en el
movimiento 51" → fila resaltada (leer la cita); "deshace nueve submetas" → fila
"51 → 7"; "esta vez guarda la roca" → fila del movimiento 20; "87… 85" → última
fila.

> Las trazas muestran cómo lo logra. Volvamos al nivel 14. Al principio el
> planificador tapa el hoyo con la roca. En el movimiento 51 se da cuenta y lo
> escribe: "sin roca para el botón, hay que rehacer desde antes de rellenar el
> hoyo". Deshace nueve submetas, justo hasta esa decisión, y esta vez guarda la
> roca. Termina en 87 movimientos; el óptimo es 85. El jerárquico retrocedió 268
> veces en ese nivel sin saber cuál decisión era la mala.

**Pasar:** después de "…cuál decisión era la mala."
**Clip opcional (+5 s):** en la edición, sobre la frase "en el movimiento 51
se da cuenta", insertar `presentacion/assets/planificador.mp4` del segundo 2
al 7 (aparece el DESHACER con la cita del modelo). En el clip completo,
`results/clips/L14_llm_planificador.mp4`, el mismo momento está en los segundos 16 a 21.

## Diapositiva 11 · Lo que estos resultados no dicen (4:00 – 4:28)

**En pantalla:** cuatro limitaciones en lista.

**Señalar:** cada viñeta al nombrarla (son cuatro frases, una por viñeta).

> Ojo con lo que esto no dice. Claude no planifica solo: A* y el simulador le
> rechazan movimientos inválidos y le avisan de callejones sin salida. Son tres
> repeticiones con un solo modelo, en niveles de un juego comercial que pudo
> haber visto. Y cada episodio cuesta unos catorce centavos de dólar y un
> minuto, contra un segundo y costo cero del jerárquico.

**Pasar:** después de "…costo cero del jerárquico."

## Diapositiva 12 · Cierre (4:28 – 4:48)

**En pantalla:** dos líneas en gris (búsqueda óptima, submetas) y la frase
principal en grande.

**Señalar:** nada; dejar que se lea la frase grande mientras se dice.

> En resumen: la búsqueda óptima da la mejor calidad, pero no escala;
> descomponer en submetas escala si el agente puede volver atrás; y el LLM sirvió
> para decidir qué hacer, con A* y el simulador revisándolo, no para reemplazar
> la búsqueda. Gracias.

**Pasar:** 1-2 s después de "Gracias."

## Diapositiva 13 · Referencias (4:48 – 4:50)

Sin narración. Dejarla 2 s para quien pause el video.

---

## Notas de producción

- **Ensayo:** leer una vez en voz alta con cronómetro y comparar con el mapa de
  tiempos. Si una diapositiva se pasa por más de 5 s, recortar ahí y no en otra.
- **Recorte de emergencia:** si el total pasa de 5:00, quitar la diapositiva 8
  (ver la nota en su sección).
- **Grabación:** voz en off sobre las diapositivas. Para ver las notas mientras
  se graba, descomentar `\setbeameroption{show notes on second screen=right}`
  en `slides.tex` y abrir el PDF con pdfpc; para la versión final, volver a
  comentarla y recompilar.
- **Clips** (en `presentacion/assets/`, se regeneran con
  `python -m experiments.make_clips` sin llamar a la API):
  - `planificador.mp4` (35 s, recortado), segundos 2 a 7: va sobre la
    diapositiva 10. Es la versión corta de `results/clips/L14_llm_planificador.mp4`
    (51 s; ahí el mismo tramo está en los segundos 16 a 21).
  - `carrera.mp4` (21 s): cuatro agentes en paralelo en el nivel 14; no está en
    el mapa de tiempos, solo si sobra.
- **Coherencia con el artículo:** los números son los mismos (22 %, 13/18,
  17/18, 12 %, 7 niveles sin vuelta atrás, 108 episodios, ~10 %, 87 frente a 85,
  9 deshacer, 268 retrocesos, US$0,14).
- **Origen de la historia del nivel 14:**
  `results/llm_traces/claude-sonnet-5-5_llm_planner_L14_r0.json`, turnos 3
  (rellena el hoyo en el movimiento 12), 12 (diagnóstico en el movimiento 51),
  12-20 (nueve deshacer) y 21 ("dejo la roca (10,7) para el botón (7,8)"). La
  repetición `_r1` comete el mismo error y lo corrige igual.
- **Si se cambia el texto:** cambiarlo aquí y en el `\note{…}` de la
  diapositiva correspondiente en `slides.tex`, para que sigan iguales.
