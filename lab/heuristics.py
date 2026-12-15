"""Heuristicas para Diamond Rush.

* `RelaxedDistances`: distancias BFS en un problema relajado donde solo las
  paredes/lava bloquean (puertas, rejas, rocas, hoyos y trampas se ignoran).
  Como el problema relajado tiene menos restricciones, sus distancias nunca
  sobreestiman las reales -> sirven para heuristicas admisibles.
* `h_admissible`: max_d [dist(jugador, d) + dist(d, meta)] sobre los diamantes
  restantes. Admisible: hay que visitar cada diamante y luego la meta.
* `h_original`: la heuristica ponderada del repositorio original
  (app/logic/goals/main_goal.py) portada a la nueva representacion. NO es
  admisible (pesos 1.5, 2, 3, ... y penalizaciones), por eso el original la usaba
  con busqueda voraz (Greedy Best-First), no A*.
"""
from __future__ import annotations

from collections import deque

from lab.env import Level, State, Pos

INF = 10 ** 9


class RelaxedDistances:
    def __init__(self, level: Level):
        self.level = level
        self.cells = [(i, j) for i in range(level.rows) for j in range(level.cols)
                      if (i, j) not in level.solid]
        self._d: dict[Pos, dict[Pos, int]] = {c: self._bfs(c) for c in self.cells}

    def _bfs(self, src: Pos) -> dict[Pos, int]:
        lv, dist, q = self.level, {src: 0}, deque([src])
        while q:
            y, x = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (y + dy, x + dx)
                if n not in dist and lv.in_bounds(n) and n not in lv.solid:
                    dist[n] = dist[(y, x)] + 1
                    q.append(n)
        return dist

    def __call__(self, a: Pos, b: Pos) -> int:
        return self._d.get(a, {}).get(b, INF)


def h_admissible(level: Level, s: State, D: RelaxedDistances) -> int:
    if not s.diamonds:
        return D(s.player, level.goal)
    return max(D(s.player, d) + D(d, level.goal) for d in s.diamonds)


# ----------------------------------------------------------------- original h
def _bfs_blocked(level: Level, s: State, start: Pos, targets, blocked) -> tuple[int, Pos | None]:
    """nearest_element_distance del original: BFS evitando celdas 'solidas'."""
    targets = set(targets)
    if not targets or start is None:
        return 99999, None
    seen, q = {start}, deque([(start, 0)])
    while q:
        cur, c = q.popleft()
        if cur in targets:
            return c, cur
        y, x = cur
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            n = (y + dy, x + dx)
            if n in seen or not level.in_bounds(n) or n in blocked:
                continue
            seen.add(n)
            q.append((n, c + 1))
    return 99999, None


def h_original(level: Level, s: State, _D=None) -> float:
    """Port fiel de MainGoal.heuristic (pesos y terminos del repositorio original)."""
    closed = level.closed_bars(s)
    # En el original las "paredes" del BFS eran: pared, lava, hoyo, puerta, reja
    blocked = level.solid | s.holes | s.doors | closed
    p = s.player

    # costo_diamantes: vecino mas cercano (Manhattan para elegir, BFS para medir)
    c_dia, cur, rem = 0, p, set(s.diamonds)
    while rem:
        closest = min(rem, key=lambda d: abs(cur[0] - d[0]) + abs(cur[1] - d[1]))
        c_dia += _bfs_blocked(level, s, cur, [closest], blocked)[0]
        cur = closest
        rem.remove(closest)

    # costo_llave_puerta
    c_key = 0
    if s.doors:
        if not s.has_key:
            dk, k = _bfs_blocked(level, s, p, s.keys, blocked)
            c_key += dk * 2
            if k:
                c_key += _bfs_blocked(level, s, k, s.doors, blocked)[0]
        else:
            c_key += _bfs_blocked(level, s, p, s.doors, blocked)[0]

    # costo_botones_rejas
    c_btn = 0
    if level.buttons and closed:
        for b in level.buttons:
            db, _ = _bfs_blocked(level, s, p, [b], blocked)
            dr, rock = _bfs_blocked(level, s, b, s.rocks, blocked)
            rc = dr * 2 + _bfs_blocked(level, s, p, [rock] if rock else [], blocked)[0]
            bar = level.button_bar.get(b)
            if bar and bar in closed:
                blocks_d = any(_bfs_blocked(level, s, bar, [d], blocked)[0] < 99999 for d in s.diamonds)
                blocks_g = _bfs_blocked(level, s, bar, [level.goal], blocked)[0] < 99999
                if blocks_d or blocks_g:
                    c_btn += (db + rc) * (3 if blocks_g else 2)

    # costo_rocas_hoyos
    c_hole = 0
    if s.holes and s.rocks:
        used = set()
        for h in s.holes:
            avail = [r for r in s.rocks if r not in used]
            if not avail:
                break
            d, r = _bfs_blocked(level, s, h, avail, blocked)
            c_hole += d
            used.add(r)
        if len(used) < len(s.holes):
            c_hole += 20 * (len(s.holes) - len(used))

    c_goal = 0 if s.diamonds else _bfs_blocked(level, s, p, [level.goal], blocked)[0]
    return 1.5 * c_dia + 2 * c_key + 3 * c_btn + 1 * c_hole + 0.5 * c_goal
