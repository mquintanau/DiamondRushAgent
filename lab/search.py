"""Algoritmos de busqueda instrumentados sobre el entorno headless.

Todos devuelven un `SearchResult` con el plan (cadena de acciones U/D/L/R) y
metricas: nodos expandidos, generados, tiempo y motivo de terminacion. Esto
permite comparar algoritmos con el mismo presupuesto computacional.

Algoritmos:
  * bfs            busqueda en amplitud (optima en numero de movimientos)
  * astar          A* con heuristica admisible (optima)
  * wastar(w)      Weighted A*: f = g + w*h (suboptima con cota w)
  * greedy(h)      Greedy Best-First: f = h  (el "A*" del repo original era esto)
"""
from __future__ import annotations

import heapq
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Optional

from lab.env import Level, State


@dataclass
class SearchResult:
    status: str                 # "solved" | "exhausted" | "node_limit" | "time_limit"
    plan: Optional[str] = None
    expanded: int = 0
    generated: int = 0
    seconds: float = 0.0
    extra: dict = field(default_factory=dict)

    @property
    def solved(self) -> bool:
        return self.status == "solved"

    @property
    def length(self) -> Optional[int]:
        return len(self.plan) if self.plan is not None else None


def _reconstruct(parents: dict, s: State) -> str:
    acts = []
    while True:
        prev = parents[s]
        if prev is None:
            break
        s, a = prev
        acts.append(a)
    return "".join(reversed(acts))


def bfs(level: Level, start: Optional[State] = None,
        goal_test: Optional[Callable[[State], bool]] = None,
        max_nodes: int = 1_000_000, max_seconds: float = 60.0) -> SearchResult:
    start = start or level.start
    goal_test = goal_test or level.is_goal
    t0 = time.perf_counter()
    if goal_test(start):
        return SearchResult("solved", "", 0, 1, 0.0)
    parents = {start: None}
    q = deque([start])
    expanded = 0
    while q:
        s = q.popleft()
        expanded += 1
        if expanded > max_nodes:
            return SearchResult("node_limit", None, expanded, len(parents), time.perf_counter() - t0)
        if (expanded & 1023) == 0 and time.perf_counter() - t0 > max_seconds:
            return SearchResult("time_limit", None, expanded, len(parents), time.perf_counter() - t0)
        for a, ns in level.successors(s):
            if ns in parents:
                continue
            parents[ns] = (s, a)
            if goal_test(ns):
                return SearchResult("solved", _reconstruct(parents, ns), expanded,
                                    len(parents), time.perf_counter() - t0)
            q.append(ns)
    return SearchResult("exhausted", None, expanded, len(parents), time.perf_counter() - t0)


def best_first(level: Level, h: Callable[[State], float], g_weight: float = 1.0,
               h_weight: float = 1.0, start: Optional[State] = None,
               goal_test: Optional[Callable[[State], bool]] = None,
               max_nodes: int = 1_000_000, max_seconds: float = 60.0,
               prune: Optional[Callable[[State], bool]] = None) -> SearchResult:
    """Busqueda primero-el-mejor generica: f = g_weight*g + h_weight*h.

    `prune(s)` -> True descarta el sucesor (restricciones que el plan debe respetar).

    (1,1) = A*,  (1,w) = Weighted A*,  (0,1) = Greedy.
    Los estados con h >= 1e9 (inalcanzables en el problema relajado) se podan.
    """
    start = start or level.start
    goal_test = goal_test or level.is_goal
    t0 = time.perf_counter()
    h0 = h(start)
    heap = [(h_weight * h0, 0, 0, start)]
    best_g = {start: 0}
    parents = {start: None}
    closed = set()
    expanded, tie, pruned = 0, 0, 0
    while heap:
        _, _, g, s = heapq.heappop(heap)
        if s in closed:
            continue
        if goal_test(s):
            return SearchResult("solved", _reconstruct(parents, s), expanded, len(parents),
                                time.perf_counter() - t0, {"pruned": pruned})
        closed.add(s)
        expanded += 1
        if expanded > max_nodes:
            return SearchResult("node_limit", None, expanded, len(parents),
                                time.perf_counter() - t0, {"pruned": pruned})
        if (expanded & 511) == 0 and time.perf_counter() - t0 > max_seconds:
            return SearchResult("time_limit", None, expanded, len(parents),
                                time.perf_counter() - t0, {"pruned": pruned})
        for a, ns in level.successors(s):
            ng = g + 1
            if ns in closed or best_g.get(ns, 1 << 30) <= ng:
                continue
            if prune is not None and prune(ns):
                pruned += 1
                continue
            hv = h(ns)
            if hv >= 1e9:
                pruned += 1
                continue
            best_g[ns] = ng
            parents[ns] = (s, a)
            tie += 1
            heapq.heappush(heap, (g_weight * ng + h_weight * hv, tie, ng, ns))
    return SearchResult("exhausted", None, expanded, len(parents),
                        time.perf_counter() - t0, {"pruned": pruned})
