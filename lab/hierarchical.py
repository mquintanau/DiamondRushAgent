"""Agente jerarquico basado en submetas (goal-based agent).

Nivel alto: decide QUE hacer (recoger el diamante X, tomar una llave, abrir una
puerta, rellenar un hoyo con una roca, poner una roca sobre un boton, ir a la
meta). Nivel bajo: A* resuelve COMO lograr esa submeta concreta.

Incluye:
  * deteccion de callejones sin salida (dead-ends) por alcanzabilidad relajada:
    si tras una submeta algun diamante o la meta quedan inalcanzables incluso
    ignorando obstaculos movibles, el estado es irrecuperable y se poda;
  * vuelta atras (backtracking) sobre la secuencia de submetas;
  * una "politica" intercambiable que ordena las submetas candidatas. La
    politica por defecto es la mas cercana primero; el agente LLM (lab/llm_agent.py)
    reemplaza esta politica por Claude.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Optional

from lab.env import Level, State, Pos
from lab.heuristics import INF, RelaxedDistances
from lab.search import SearchResult, best_first


# ------------------------------------------------------------------ submetas
@dataclass(frozen=True)
class Subgoal:
    kind: str          # diamond | key | door | hole | button | goal
    target: Pos
    rock: Optional[Pos] = None   # para hole/button: roca concreta a empujar

    def describe(self) -> str:
        names = {"diamond": "recoger diamante", "key": "tomar llave", "door": "abrir puerta",
                 "hole": "rellenar hoyo con una roca", "button": "poner roca sobre boton",
                 "goal": "ir a la meta"}
        txt = f"{names[self.kind]} en (fila {self.target[0]}, col {self.target[1]})"
        if self.rock is not None:
            txt += f" usando la roca de (fila {self.rock[0]}, col {self.rock[1]})"
        return txt


def _rock_options(level: Level, s: State, target: Pos, D: Optional[RelaxedDistances],
                  k: int) -> list:
    """Opciones de roca para llevar a `target`: None (=cualquiera libre, se prueba
    primero) y luego las k rocas concretas mas prometedoras. Elegir una roca
    concreta es la unica forma de mover una roca que ya esta sobre un boton."""
    if D is None or k <= 0:
        return [None]
    scored = sorted((D(r, target) + max(D(s.player, r) - 1, 0), r) for r in s.rocks)
    return [None] + [r for v, r in scored if v < INF][:k]


def candidate_subgoals(level: Level, s: State, D: Optional[RelaxedDistances] = None,
                       rocks_per_target: int = 3) -> list[Subgoal]:
    c = [Subgoal("diamond", d) for d in sorted(s.diamonds)]
    if not s.has_key and s.doors:
        c += [Subgoal("key", k) for k in sorted(s.keys)]
    if s.has_key:
        c += [Subgoal("door", d) for d in sorted(s.doors)]
    if s.rocks:
        for h in sorted(s.holes):
            c += [Subgoal("hole", h, r) for r in _rock_options(level, s, h, D, rocks_per_target)]
        closed = level.closed_bars(s)
        for b in sorted(level.buttons):
            bar = level.button_bar.get(b)
            if b not in s.rocks and (bar is None or bar in closed):
                c += [Subgoal("button", b, r) for r in _rock_options(level, s, b, D, rocks_per_target)]
    if not s.diamonds:
        c.append(Subgoal("goal", level.goal))
    return c


def goal_test(level: Level, sg: Subgoal) -> Callable[[State], bool]:
    t, rk = sg.target, sg.rock
    if rk is not None and sg.kind == "hole":
        return lambda s: t not in s.holes and rk not in s.rocks
    if rk is not None and sg.kind == "button":
        return lambda s: t in s.rocks and rk not in s.rocks
    return {
        "diamond": lambda s: t not in s.diamonds,
        "key": lambda s: t not in s.keys,
        "door": lambda s: t not in s.doors,
        "hole": lambda s: t not in s.holes,
        "button": lambda s: t in s.rocks,
        "goal": level.is_goal,
    }[sg.kind]


def subgoal_h(level: Level, sg: Subgoal, D: RelaxedDistances) -> Callable[[State], float]:
    t = sg.target
    if sg.kind in ("hole", "button"):
        # el jugador debe llegar junto a una roca y empujarla hasta el objetivo
        def h(s: State) -> float:
            best = INF
            for r in ((sg.rock,) if sg.rock is not None and sg.rock in s.rocks else s.rocks):
                v = max(D(s.player, r) - 1, 0) + D(r, t)
                best = min(best, v)
            return best if best < INF else 1e9
        return h
    return lambda s: (lambda v: v if v < INF else 1e9)(D(s.player, t))


def protected_buttons(level: Level, s: State, sg: Subgoal) -> frozenset:
    """Botones con roca encima que el plan de bajo nivel NO debe liberar.

    Evita la interferencia entre submetas (clobbering): sin esto, el plan optimo
    para p.ej. 'abrir puerta' puede empujar la roca fuera de un boton y cerrar una
    reja ya abierta, dejando el nivel sin solucion."""
    return frozenset(b for b in level.buttons if b in s.rocks and b != sg.rock)


def plan_subgoal(level: Level, s: State, sg: Subgoal, D: RelaxedDistances,
                 max_nodes: int = 30_000, max_seconds: float = 5.0,
                 protect: bool = True) -> SearchResult:
    """A* para una submeta, con dos restricciones de 'minimo compromiso':
      1. no liberar botones ya presionados por rocas (protect);
      2. primero intentar SIN rellenar hoyos ajenos a la submeta (las rocas son
         un recurso escaso); si no hay plan asi, se relaja esta restriccion.
    """
    prot = protected_buttons(level, s, sg) if protect else frozenset()
    keep_holes = s.holes - {sg.target} if sg.kind == "hole" else s.holes

    def strict(ns: State) -> bool:
        return (not prot <= ns.rocks) or not keep_holes <= ns.holes

    def loose(ns: State) -> bool:
        return not prot <= ns.rocks

    h, gt = subgoal_h(level, sg, D), goal_test(level, sg)
    expanded = 0
    for prune in ((strict, loose) if protect else (None,)):
        if prune is loose and not keep_holes:
            break                          # sin hoyos que conservar: ya se probo
        r = best_first(level, h, start=s, goal_test=gt, max_nodes=max_nodes,
                       max_seconds=max_seconds, prune=prune)
        expanded += r.expanded
        if r.solved:
            break
    r.expanded = expanded
    return r


# ---------------------------------------------------------- dead-end checks
def dead_end_reason(level: Level, s: State) -> Optional[str]:
    """Devuelve un texto si el estado es irrecuperable (prueba relajada), o None."""
    blocked = level.solid | s.active_traps
    if not s.rocks:
        blocked = blocked | s.holes          # sin rocas, los hoyos son permanentes
    if not s.has_key and not s.keys:
        blocked = blocked | s.doors          # sin llaves, las puertas son permanentes
    seen, q = {s.player}, deque([s.player])
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (y + dy, x + dx)
            if n not in seen and level.in_bounds(n) and n not in blocked:
                seen.add(n)
                q.append(n)
    lost = [d for d in s.diamonds if d not in seen]
    if lost:
        return f"diamante(s) inalcanzable(s): {sorted(lost)}"
    if level.goal not in seen:
        return "la meta quedo inalcanzable"
    needed_doors = len(s.doors)
    if needed_doors and (len(s.keys) + int(s.has_key)) == 0:
        # puertas sin llaves posibles: solo es problema si bloquean algo (ya cubierto)
        pass
    return None


# ------------------------------------------------------------------ agente
@dataclass
class AgentResult:
    status: str
    plan: Optional[str]
    subgoals: list = field(default_factory=list)
    low_level_expanded: int = 0
    low_level_calls: int = 0
    backtracks: int = 0
    dead_ends: int = 0
    seconds: float = 0.0

    @property
    def solved(self):
        return self.status == "solved"

    @property
    def length(self):
        return len(self.plan) if self.plan is not None else None


Policy = Callable[[Level, State, list], list]


def nearest_first(level: Level, s: State, cands: list, D: RelaxedDistances) -> list:
    """Ordena por distancia relajada (barata); la meta y diamantes primero en empates."""
    pri = {"diamond": 0, "goal": 0, "key": 1, "door": 1, "button": 2, "hole": 2}

    def key(sg):
        return (subgoal_h(level, sg, D)(s), pri[sg.kind])
    return sorted(cands, key=key)


class HierarchicalAgent:
    def __init__(self, level: Level, backtracking: bool = True, dead_end_check: bool = True,
                 low_max_nodes: int = 30_000, max_seconds: float = 120.0,
                 max_low_expanded: int = 3_000_000, rocks_per_target: int = 2,
                 protect: bool = True):
        self.level = level
        self.D = RelaxedDistances(level)
        self.backtracking = backtracking
        self.dead_end_check = dead_end_check
        self.low_max_nodes = low_max_nodes
        self.max_seconds = max_seconds
        self.max_low_expanded = max_low_expanded
        self.rocks_per_target = rocks_per_target
        self.protect = protect

    def candidates(self, s: State) -> list:
        return candidate_subgoals(self.level, s, self.D, self.rocks_per_target)

    def order(self, s: State, cands: list) -> list:
        return nearest_first(self.level, s, cands, self.D)

    def solve(self, start: Optional[State] = None) -> AgentResult:
        lv, t0 = self.level, time.perf_counter()
        res = AgentResult("failed", None)
        seen: set[State] = set()

        def budget_left():
            return (time.perf_counter() - t0 < self.max_seconds
                    and res.low_level_expanded < self.max_low_expanded)

        # pila de (estado, plan acumulado, submetas, iterador de candidatas)
        s0 = start or lv.start
        if lv.is_goal(s0):
            return AgentResult("solved", "", seconds=time.perf_counter() - t0)
        root_cands = iter(self.order(s0, self.candidates(s0)))
        stack = [(s0, "", [], root_cands)]
        seen.add(s0)
        while stack:
            if not budget_left():
                res.status = "budget"
                break
            s, plan, sgs, it = stack[-1]
            sg = next(it, None)
            if sg is None:                       # sin mas opciones: retroceder
                stack.pop()
                res.backtracks += 1
                if not self.backtracking:
                    break
                continue
            r = plan_subgoal(lv, s, sg, self.D, self.low_max_nodes, protect=self.protect)
            res.low_level_calls += 1
            res.low_level_expanded += r.expanded
            if not r.solved:
                continue
            ns, _ = lv.run(r.plan, s)
            if ns in seen:
                continue
            seen.add(ns)
            new_plan, new_sgs = plan + r.plan, sgs + [sg]
            if lv.is_goal(ns):
                res.status, res.plan, res.subgoals = "solved", new_plan, new_sgs
                break
            if self.dead_end_check and dead_end_reason(lv, ns):
                res.dead_ends += 1
                continue
            stack.append((ns, new_plan, new_sgs,
                          iter(self.order(ns, self.candidates(ns)))))
            if not self.backtracking:
                # sin backtracking: compromiso con la primera submeta factible
                stack = [stack[-1]]
        res.seconds = time.perf_counter() - t0
        return res


# ---------------------------------------------------------------- portafolio
def portfolio_solve(level: Level, start: Optional[State] = None, max_seconds: float = 60.0,
                    D: Optional[RelaxedDistances] = None) -> AgentResult:
    """Agente portafolio: primero el jerarquico (rapido), si falla Weighted A* (w=3).

    Los dos enfoques fallan en niveles distintos (ver resultados), asi que
    combinarlos aumenta la cobertura con poco costo."""
    from lab.heuristics import h_admissible
    t0 = time.perf_counter()
    r = HierarchicalAgent(level, max_seconds=max_seconds / 2).solve(start)
    if r.solved:
        return r
    D = D or RelaxedDistances(level)
    w = best_first(level, lambda s: h_admissible(level, s, D), h_weight=3.0, start=start,
                   max_nodes=2_000_000, max_seconds=max(1.0, max_seconds - (time.perf_counter() - t0)))
    out = AgentResult("solved" if w.solved else w.status, w.plan,
                      low_level_expanded=r.low_level_expanded + w.expanded,
                      low_level_calls=r.low_level_calls, backtracks=r.backtracks,
                      dead_ends=r.dead_ends)
    out.seconds = time.perf_counter() - t0
    return out
