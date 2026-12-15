"""Agentes LLM (Claude) para Diamond Rush.

Dos variantes, para aislar el aporte del LLM y el de la busqueda simbolica:

  * LLMPlannerAgent  (neuro-simbolico): Claude actua como politica de ALTO nivel.
    En cada turno ve el mapa, el inventario y la lista de submetas candidatas
    (con el costo que A* estima para cada una) y decide cual ejecutar, o deshacer.
    El "como" lo resuelve A* (lab/hierarchical.plan_subgoal). Es la misma
    arquitectura que HierarchicalAgent, cambiando la heuristica 'mas cercana
    primero' + backtracking automatico por el criterio del LLM.

  * LLMDirectAgent (solo LLM): Claude emite directamente secuencias de
    movimientos (U/D/L/R) que el simulador ejecuta; recibe el mapa resultante.
    Sin busqueda. Sirve como linea base de "que tan bien planifica un LLM solo".

Bucle agentico manual sobre la Messages API (registro completo de cada paso,
presupuesto de turnos y ejecucion local del simulador).

Requiere credenciales de Anthropic:  `ant auth login`  o  ANTHROPIC_API_KEY.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from lab.env import RENDER_LEGEND, Level, State
from lab.heuristics import RelaxedDistances
from lab.hierarchical import (Subgoal, candidate_subgoals, dead_end_reason, plan_subgoal)

DEFAULT_MODEL = os.environ.get("DR_LLM_MODEL", "claude-opus-5-5")
DEFAULT_EFFORT = os.environ.get("DR_LLM_EFFORT", "medium")

# Precios por millon de tokens (USD) para estimar costo de los experimentos.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.0, 40.0),
}

RULES = f"""Estas jugando un nivel de un juego de rompecabezas por cuadricula (estilo Diamond Rush).
Reglas:
- El jugador (@) se mueve una casilla arriba/abajo/izquierda/derecha. Paredes y lava (#) bloquean.
- Debes recoger TODOS los diamantes (*) y luego llegar a la meta (G). La meta esta cerrada mientras queden diamantes.
- Rocas (R): se empujan una casilla si la casilla siguiente esta libre. Una roca empujada a un hoyo (O) lo rellena y desaparece; el hoyo se vuelve piso. El jugador no puede pisar hoyos.
- Llaves (k) y puertas (D): el jugador lleva como maximo una llave; al cruzar una puerta la gasta y la puerta desaparece.
- Trampas (t): al SALIR de una trampa esta se activa (X) y queda solida para siempre. Cuidado con cerrarte caminos.
- Botones (b) y rejas (| cerrada, _ abierta): cada boton controla una reja. La reja esta abierta solo mientras el boton tenga encima al jugador o una roca.
- Las rocas son un recurso escaso: si gastas una en el lugar equivocado el nivel puede quedar sin solucion.
Leyenda del mapa: {RENDER_LEGEND}.
Coordenadas: (fila, col), fila 0 arriba, col 0 a la izquierda."""

PLANNER_SYSTEM = RULES + """

Tu rol: eres el PLANIFICADOR de alto nivel. Un planificador de bajo nivel (A*) se encarga
de los movimientos exactos. En cada turno recibiras el mapa y una lista numerada de submetas
candidatas con su costo estimado en movimientos (o 'no factible ahora').
- Usa `ejecutar_submeta` con el numero de la submeta que mas acerque a resolver el nivel.
- Piensa en el ORDEN: que submetas habilitan otras (llaves antes que puertas, rocas en botones
  para abrir rejas, rellenar hoyos que bloquean caminos) y cuales destruyen opciones
  (activar trampas, gastar rocas).
- Si detectas que el estado ya no tiene solucion (o el sistema te lo advierte), usa `deshacer`.
- Explica tu razon en una frase en el campo `razon`. Sigue hasta completar el nivel."""

DIRECT_SYSTEM = RULES + """

Tu rol: controlas directamente al jugador. Usa `mover` con una secuencia de letras
U (arriba), D (abajo), L (izquierda), R (derecha), por ejemplo "RRDDL". El simulador ejecuta
los movimientos en orden y se detiene en el primero que sea invalido, devolviendote el mapa.
Puedes usar `reiniciar` para volver al inicio del nivel. Sigue hasta completar el nivel."""

PLANNER_TOOLS = [
    {
        "name": "ejecutar_submeta",
        "description": "Ejecuta la submeta candidata indicada (A* calcula los movimientos) y devuelve el nuevo estado del nivel.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "Numero de la submeta en la lista actual."},
                "razon": {"type": "string", "description": "Una frase con la razon de la eleccion."},
            },
            "required": ["id", "razon"],
            "additionalProperties": False,
        },
    },
    {
        "name": "deshacer",
        "description": "Deshace la ultima submeta ejecutada y vuelve al estado anterior.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"razon": {"type": "string"}},
            "required": ["razon"],
            "additionalProperties": False,
        },
    },
]

DIRECT_TOOLS = [
    {
        "name": "mover",
        "description": "Ejecuta una secuencia de movimientos U/D/L/R y devuelve el mapa resultante.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"secuencia": {"type": "string", "description": "Letras U, D, L, R."}},
            "required": ["secuencia"],
            "additionalProperties": False,
        },
    },
    {
        "name": "reiniciar",
        "description": "Reinicia el nivel desde el estado inicial.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
]


@dataclass
class LLMResult:
    agent: str
    level: int
    model: str
    status: str = "failed"
    plan: Optional[str] = None
    turns: int = 0
    tool_calls: int = 0
    undos: int = 0
    invalid_actions: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    seconds: float = 0.0
    trace: list = field(default_factory=list)

    @property
    def solved(self):
        return self.status == "solved"

    @property
    def length(self):
        return len(self.plan) if self.plan is not None else None

    def cost_usd(self) -> float:
        pin, pout = PRICES.get(self.model, (4.0, 20.0))
        uncached = self.input_tokens
        return (uncached * pin + self.cache_write_tokens * pin * 1.25
                + self.cache_read_tokens * pin * 0.1 + self.output_tokens * pout) / 1e6


def _crop(level: Level, s: State) -> str:
    """Mapa recortado con indices de fila/columna (ahorra tokens, quita bordes de pared)."""
    r0, r1, c0, c1 = level.crop_bounds()
    r0, c0 = max(r0 - 1, 0), max(c0 - 1, 0)
    r1, c1 = min(r1 + 1, level.rows - 1), min(c1 + 1, level.cols - 1)
    lines = level.render(s).split("\n")
    header = "    " + "".join(str(j % 10) for j in range(c0, c1 + 1))
    body = [f"{i:2d}  " + lines[i][c0:c1 + 1] for i in range(r0, r1 + 1)]
    return "\n".join([header] + body)


def _inventory(level: Level, s: State) -> str:
    return (f"Jugador en {s.player}; llave: {'si' if s.has_key else 'no'}; "
            f"diamantes restantes: {len(s.diamonds)}; rocas: {len(s.rocks)}; "
            f"hoyos: {len(s.holes)}; rejas cerradas: {sorted(level.closed_bars(s))}")


class _BaseLLMAgent:
    name = "llm"

    def __init__(self, level: Level, client: Any = None, model: str = DEFAULT_MODEL,
                 effort: str = DEFAULT_EFFORT, max_turns: int = 60, verbose: bool = False):
        self.level, self.model, self.effort = level, model, effort
        self.max_turns, self.verbose = max_turns, verbose
        if client is None:
            import anthropic
            client = anthropic.Anthropic()
        self.client = client

    # --- llamada al modelo -------------------------------------------------
    def _call(self, system: str, tools: list, messages: list):
        client = self.client.with_options(max_retries=8) if hasattr(self.client, "with_options") else self.client
        return client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            system=system,
            tools=tools,
            tool_choice={"type": "auto", "disable_parallel_tool_use": True},
            messages=messages,
            thinking={"type": "adaptive"},
            output_config={"effort": self.effort},
            cache_control={"type": "ephemeral"},     # cachea el prefijo creciente
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                      # reintento ante rechazos de seguridad
        )

    def _account(self, res: LLMResult, response) -> None:
        u = response.usage
        res.input_tokens += getattr(u, "input_tokens", 0) or 0
        res.output_tokens += getattr(u, "output_tokens", 0) or 0
        res.cache_read_tokens += getattr(u, "cache_read_input_tokens", 0) or 0
        res.cache_write_tokens += getattr(u, "cache_creation_input_tokens", 0) or 0

    def _log(self, *a):
        if self.verbose:
            print(*a, flush=True)

    # --- bucle agentico ----------------------------------------------------
    def run(self) -> LLMResult:
        res = LLMResult(self.name, self.level.id, self.model)
        t0 = time.perf_counter()
        system, tools = self.system_prompt(), self.tools()
        messages = [{"role": "user", "content": self.initial_observation()}]
        nudges = 0
        while res.turns < self.max_turns and not self.done():
            response = self._call(system, tools, messages)
            res.turns += 1
            self._account(res, response)
            if response.stop_reason == "refusal":
                res.status = "refusal"
                break
            messages.append({"role": "assistant", "content": response.content})
            uses = [b for b in response.content if b.type == "tool_use"]
            if not uses:
                if response.stop_reason == "pause_turn":
                    continue
                nudges += 1
                if nudges > 2:
                    res.status = "gave_up"
                    break
                messages.append({"role": "user", "content":
                                 "El nivel no esta completo. Continua usando las herramientas."})
                continue
            results = []
            for tu in uses:
                res.tool_calls += 1
                text, is_error = self.execute(tu.name, tu.input, res)
                res.trace.append({"turn": res.turns, "tool": tu.name, "input": tu.input,
                                  "error": is_error, "result": text[:300]})
                self._log(f"[{res.turns}] {tu.name} {json.dumps(tu.input, ensure_ascii=False)}"
                          f" -> {'ERROR ' if is_error else ''}{text.splitlines()[0]}")
                results.append({"type": "tool_result", "tool_use_id": tu.id,
                                "content": text, "is_error": is_error})
            messages.append({"role": "user", "content": results})
        if self.done():
            res.status = "solved"
            res.plan = self.plan()
        elif res.status == "failed" and res.turns >= self.max_turns:
            res.status = "turn_limit"
        res.seconds = time.perf_counter() - t0
        return res

    # --- a implementar por cada variante ----------------------------------
    def system_prompt(self) -> str: ...
    def tools(self) -> list: ...
    def initial_observation(self) -> str: ...
    def execute(self, name: str, args: dict, res: LLMResult) -> tuple[str, bool]: ...
    def done(self) -> bool: ...
    def plan(self) -> str: ...


class LLMPlannerAgent(_BaseLLMAgent):
    """Claude decide la submeta; A* la ejecuta."""
    name = "llm_planner"

    def __init__(self, level: Level, low_max_nodes: int = 30_000, **kw):
        super().__init__(level, **kw)
        self.D = RelaxedDistances(level)
        self.low_max_nodes = low_max_nodes
        self.history: list[tuple[State, str]] = [(level.start, "")]   # (estado, plan)
        self._cands: list[tuple[Subgoal, Optional[str]]] = []

    def system_prompt(self):
        return PLANNER_SYSTEM

    def tools(self):
        return PLANNER_TOOLS

    @property
    def state(self) -> State:
        return self.history[-1][0]

    def _refresh_candidates(self) -> str:
        s = self.state
        self._cands = []
        lines = []
        for sg in candidate_subgoals(self.level, s, self.D, rocks_per_target=2):
            r = plan_subgoal(self.level, s, sg, self.D, self.low_max_nodes)
            self._cands.append((sg, r.plan if r.solved else None))
            cost = f"{r.length} movimientos" if r.solved else "no factible ahora"
            lines.append(f"  {len(self._cands) - 1}. {sg.describe()} -> {cost}")
        return "\n".join(lines) if lines else "  (ninguna)"

    def observation(self, header: str = "") -> str:
        s = self.state
        warn = dead_end_reason(self.level, s)
        parts = [header] if header else []
        parts += [f"Movimientos usados: {len(self.history[-1][1])}", _inventory(self.level, s),
                  "Mapa:", _crop(self.level, s)]
        cands = self._refresh_candidates()
        if not warn and not any(p is not None for _, p in self._cands):
            warn = "ninguna submeta es alcanzable desde aqui"
        if warn:
            parts.append(f"ADVERTENCIA: estado sin solucion ({warn}). Considera `deshacer`.")
        parts += ["Submetas candidatas:", cands]
        return "\n".join(parts)

    def initial_observation(self):
        return self.observation("Nivel nuevo. Elige la primera submeta.")

    def execute(self, name, args, res):
        if name == "deshacer":
            if len(self.history) == 1:
                return "No hay nada que deshacer.\n" + self.observation(), True
            self.history.pop()
            res.undos += 1
            return self.observation("Se deshizo la ultima submeta."), False
        if name != "ejecutar_submeta":
            res.invalid_actions += 1
            return f"Herramienta desconocida: {name}", True
        i = args.get("id")
        if not isinstance(i, int) or not 0 <= i < len(self._cands):
            res.invalid_actions += 1
            return f"Id invalido {i}. Elige un numero de la lista.\n" + self.observation(), True
        sg, plan = self._cands[i]
        if plan is None:
            res.invalid_actions += 1
            return "Esa submeta no es factible desde el estado actual.\n" + self.observation(), True
        s, prev_plan = self.history[-1]
        ns, _ = self.level.run(plan, s)
        self.history.append((ns, prev_plan + plan))
        if self.level.is_goal(ns):
            return f"NIVEL COMPLETADO en {len(prev_plan + plan)} movimientos.", False
        return self.observation(f"Submeta '{sg.describe()}' cumplida ({len(plan)} movimientos)."), False

    def done(self):
        return self.level.is_goal(self.state)

    def plan(self):
        return self.history[-1][1]


class LLMDirectAgent(_BaseLLMAgent):
    """Claude mueve directamente al jugador (sin busqueda)."""
    name = "llm_direct"

    def __init__(self, level: Level, **kw):
        super().__init__(level, **kw)
        self.s, self.moves = level.start, ""

    def system_prompt(self):
        return DIRECT_SYSTEM

    def tools(self):
        return DIRECT_TOOLS

    def observation(self, header=""):
        warn = dead_end_reason(self.level, self.s)
        parts = [header] if header else []
        parts += [f"Movimientos usados: {len(self.moves)}", _inventory(self.level, self.s),
                  "Mapa:", _crop(self.level, self.s)]
        if warn:
            parts.append(f"ADVERTENCIA: estado sin solucion ({warn}). Considera `reiniciar`.")
        return "\n".join(parts)

    def initial_observation(self):
        return self.observation("Nivel nuevo.")

    def execute(self, name, args, res):
        if name == "reiniciar":
            self.s, self.moves = self.level.start, ""
            res.undos += 1
            return self.observation("Nivel reiniciado."), False
        if name != "mover":
            res.invalid_actions += 1
            return f"Herramienta desconocida: {name}", True
        seq = "".join(c for c in str(args.get("secuencia", "")).upper() if c in "UDLR")
        if not seq:
            res.invalid_actions += 1
            return "Secuencia vacia o invalida. Usa solo U, D, L, R.", True
        ns, n = self.level.run(seq, self.s)
        self.moves += seq[:n]
        self.s = ns
        if self.level.is_goal(ns):
            return f"NIVEL COMPLETADO en {len(self.moves)} movimientos.", False
        msg = f"Se ejecutaron {n} de {len(seq)} movimientos."
        if n < len(seq):
            res.invalid_actions += 1
            msg += f" El movimiento {n + 1} ('{seq[n]}') era invalido; la secuencia se detuvo ahi."
        return self.observation(msg), False

    def done(self):
        return self.level.is_goal(self.s)

    def plan(self):
        return self.moves
