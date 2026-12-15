"""Agentes con estado de creencia para el mapeo boton -> reja (observabilidad parcial).

En niveles con varios botones el agente NO sabe que boton abre que reja. Solo lo
observa cuando un boton se presiona (por el jugador o por una roca): en ese
momento ve que reja se abre. Comparamos cuatro estrategias:

  * oracle         conoce el mapeo real (cota inferior de costo).
  * probe_reset    estrategia del repo original: visitar cada boton (menos el
                   ultimo), observar y reiniciar el nivel; luego resolver.
  * prior_probe    igual, pero antes descarta las hipotesis bajo las cuales el
                   nivel no tiene solucion (razonar antes de actuar); solo explora
                   si sigue habiendo ambiguedad y elige el boton mas informativo.
  * optimistic     planifica con la hipotesis mas prometedora y la ejecuta;
                   observa en linea, actualiza la creencia y re-planifica desde el
                   estado actual si la hipotesis se refuta (sin reiniciar, salvo
                   que ya no haya solucion desde ahi).

Evaluacion: como el mapeo real se desconoce en algunos niveles, cada estrategia se
evalua tomando como "mundo real" cada hipotesis resoluble (promedio sobre mundos).
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

from lab.env import Level, State
from lab.hierarchical import portfolio_solve
from lab.search import best_first

Map = tuple  # tupla ordenada de pares (boton, reja): hashable


def all_maps(level: Level) -> list[Map]:
    buttons, bars = sorted(level.buttons), sorted(level.bars)
    return [tuple(zip(buttons, perm)) for perm in itertools.permutations(bars, len(buttons))]


class Planner:
    """Resuelve (nivel, hipotesis, estado inicial) con cache."""

    def __init__(self, level: Level, max_seconds: float = 30.0):
        self.level, self.max_seconds = level, max_seconds
        self._cache: dict = {}
        self.calls = 0
        self.seconds = 0.0

    def plan(self, m: Map, start: Optional[State] = None) -> Optional[str]:
        key = (m, start)
        if key not in self._cache:
            t0 = time.perf_counter()
            self.calls += 1
            lv = self.level.with_button_map(dict(m))
            r = portfolio_solve(lv, start, max_seconds=self.max_seconds)
            self._cache[key] = r.plan if r.solved else None
            self.seconds += time.perf_counter() - t0
        return self._cache[key]


def press_plan(level: Level, button, start: State) -> Optional[str]:
    """Camino mas corto para que el jugador pise `button` (sondeo)."""
    from lab.heuristics import RelaxedDistances
    D = RelaxedDistances(level)
    r = best_first(level, lambda s: min(D(s.player, button), 1e9), start=start,
                   goal_test=lambda s: s.player == button or button in s.rocks,
                   max_nodes=200_000, max_seconds=10)
    return r.plan if r.solved else None


@dataclass
class EpisodeResult:
    strategy: str
    true_map: Map
    solved: bool
    moves: int = 0            # movimientos totales ejecutados (incluye exploracion)
    final_plan: int = 0       # longitud del tramo final que resolvio el nivel
    resets: int = 0
    probes: int = 0
    replans: int = 0
    belief_trace: list = field(default_factory=list)


def consistent(belief: list[Map], observed: dict) -> list[Map]:
    return [m for m in belief if all(dict(m).get(b) == bar for b, bar in observed.items())]


def _observe(level_true: Level, s: State, observed: dict) -> None:
    """Botones presionados en `s` revelan su reja (el juego muestra cual se abre)."""
    for b in level_true.buttons:
        if (s.player == b or b in s.rocks) and b not in observed:
            observed[b] = level_true.button_bar[b]


# ------------------------------------------------------------------ estrategias
def run_oracle(level: Level, true_map: Map, planner: Planner) -> EpisodeResult:
    plan = planner.plan(true_map)
    return EpisodeResult("oracle", true_map, plan is not None,
                         moves=len(plan or ""), final_plan=len(plan or ""))


def _probe_then_solve(level: Level, true_map: Map, planner: Planner, belief: list[Map],
                      name: str, smart: bool) -> EpisodeResult:
    lv_true = level.with_button_map(dict(true_map))
    res = EpisodeResult(name, true_map, False)
    observed: dict = {}
    res.belief_trace.append(len(belief))
    remaining = sorted(level.buttons, key=lambda b: len(press_plan(lv_true, b, level.start) or "x" * 999))
    while len(belief) > 1 and remaining:
        if smart:
            # el boton cuyo resultado divide mejor la creencia (max. informacion)
            def split(b):
                outcomes = {}
                for m in belief:
                    outcomes.setdefault(dict(m)[b], 0)
                    outcomes[dict(m)[b]] += 1
                return max(outcomes.values())
            remaining.sort(key=split)
        b = remaining.pop(0)
        p = press_plan(lv_true, b, level.start)
        if p is None:
            continue
        s, n = lv_true.run(p)
        res.moves += n
        res.probes += 1
        _observe(lv_true, s, observed)
        belief = consistent(belief, observed)
        res.belief_trace.append(len(belief))
        res.resets += 1                      # refrescar el nivel tras sondear
    m = belief[0] if belief else true_map
    plan = planner.plan(m)
    if plan is not None:
        s, n = lv_true.run(plan)
        res.moves += n
        res.final_plan = n
        res.solved = lv_true.is_goal(s)
    return res


def run_probe_reset(level, true_map, planner):
    return _probe_then_solve(level, true_map, planner, all_maps(level), "probe_reset", smart=False)


def run_prior_probe(level, true_map, planner, solvable: list[Map]):
    return _probe_then_solve(level, true_map, planner, list(solvable), "prior_probe", smart=True)


def run_optimistic(level: Level, true_map: Map, planner: Planner, solvable: list[Map],
                   max_replans: int = 20) -> EpisodeResult:
    lv_true = level.with_button_map(dict(true_map))
    res = EpisodeResult("optimistic", true_map, False)
    belief = list(solvable)
    observed: dict = {}
    s = level.start
    _observe(lv_true, s, observed)
    belief = consistent(belief, observed)
    res.belief_trace.append(len(belief))
    segment = 0
    while res.replans <= max_replans:
        # hipotesis mas prometedora: la de plan mas corto desde el estado actual
        options = [(len(p), m, p) for m in belief if (p := planner.plan(m, s)) is not None]
        if not options:
            if s == level.start:
                return res
            s, segment = level.start, 0      # sin salida desde aqui: reiniciar
            res.resets += 1
            continue
        _, m, plan = min(options, key=lambda x: x[0])
        refuted = False
        for a in plan:
            ns = lv_true.step(s, a)
            if ns is None:                   # la realidad contradice al plan
                refuted = True
                break
            s = ns
            res.moves += 1
            segment += 1
            before = len(observed)
            _observe(lv_true, s, observed)
            if len(observed) > before:
                belief = consistent(belief, observed)
                res.belief_trace.append(len(belief))
                if m not in belief:
                    refuted = True
                    break
        if lv_true.is_goal(s):
            res.solved, res.final_plan = True, segment
            return res
        res.replans += 1
        if not refuted:                      # plan terminado sin exito (no deberia)
            belief = [x for x in belief if x != m]
    return res


def evaluate_level(level: Level, max_seconds: float = 30.0) -> list[EpisodeResult]:
    planner = Planner(level, max_seconds)
    maps = all_maps(level)
    solvable = [m for m in maps if planner.plan(m) is not None]
    out = []
    for true_map in solvable:
        out.append(run_oracle(level, true_map, planner))
        out.append(run_probe_reset(level, true_map, planner))
        out.append(run_prior_probe(level, true_map, planner, solvable))
        out.append(run_optimistic(level, true_map, planner, solvable))
    return out
