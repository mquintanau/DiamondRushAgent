"""Entorno headless y rapido de Diamond Rush.

Re-implementa el modelo de transicion de `app/logic/game/game.py` con una
representacion inmutable y compacta del estado (NamedTuple de frozensets), lo que
permite hashing barato y explorar millones de estados.

Reglas (iguales al modelo original salvo lo indicado):
  * Paredes y lava son solidas. Hoyos son solidos para el jugador; una roca
    empujada a un hoyo lo rellena (ambos desaparecen).
  * Puertas: solo se cruzan con llave; la llave se consume y la puerta desaparece.
    El jugador solo carga una llave a la vez.
  * Trampas: al SALIR de una celda trampa, esta se activa y se vuelve solida.
  * Rocas: se empujan si la celda siguiente esta libre (no solida, sin roca,
    puerta, reja cerrada, trampa activada, ni meta si quedan diamantes).
  * Botones = placas de presion: una reja esta abierta mientras su boton este
    ocupado por el jugador o por una roca. (El original no cerraba la reja cuando
    una roca salia del boton; aqui se usa la semantica de placa en ambos casos.)
  * Meta: solo accesible cuando no quedan diamantes. Objetivo: llegar a ella.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple, Optional

Pos = tuple[int, int]

ACTIONS: dict[str, Pos] = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
ACTION_NAMES = {"U": "up", "D": "down", "L": "left", "R": "right"}

# Simbolos ASCII producidos por el pipeline de vision (app/utils/world_repr.py)
WALL, LAVA = "■", "l"


class State(NamedTuple):
    player: Pos
    has_key: bool
    rocks: frozenset
    diamonds: frozenset
    keys: frozenset
    doors: frozenset
    holes: frozenset
    active_traps: frozenset


@dataclass
class Level:
    id: int
    rows: int
    cols: int
    solid: frozenset          # paredes y lava (nunca cambian)
    goal: Pos
    traps: frozenset          # celdas trampa (activadas o no)
    buttons: frozenset
    bars: frozenset
    button_bar: dict          # boton -> reja que controla (puede ser parcial)
    start: State
    bar_button: dict = field(default_factory=dict)

    def __post_init__(self):
        self.bar_button = {bar: b for b, bar in self.button_bar.items()}

    # ------------------------------------------------------------------ parsing
    @staticmethod
    def from_ascii(level_id: int, grid: list[list[str]],
                   button_bar: Optional[dict] = None) -> "Level":
        solid, traps, buttons, bars = set(), set(), set(), set()
        rocks, diamonds, keys, doors, holes, active = set(), set(), set(), set(), set(), set()
        player, has_key, goal = None, False, None
        for i, row in enumerate(grid):
            for j, c in enumerate(row):
                p = (i, j)
                if c in (WALL, LAVA):
                    solid.add(p)
                elif c == "d":
                    diamonds.add(p)
                elif c == "g":
                    goal = p
                elif c == "p":
                    player = p
                elif c == "r":
                    rocks.add(p)
                elif c == "t":
                    traps.add(p)
                elif c == "h":
                    holes.add(p)
                elif c == "D":
                    doors.add(p)
                elif c == "k":
                    keys.add(p)
                elif c == "b":
                    buttons.add(p)
                elif c == "B":
                    bars.add(p)
                elif c == "*":            # roca sobre trampa
                    rocks.add(p); traps.add(p)
                elif c == "^":            # trampa ya activada
                    traps.add(p); active.add(p)
                elif c == "pk":
                    player, has_key = p, True
                elif c == "-":            # roca sobre boton
                    rocks.add(p); buttons.add(p)
                elif c == "_":            # reja abierta
                    bars.add(p)
                elif c == "pb":
                    player = p; buttons.add(p)
                elif c == "rb":           # roca sobre reja
                    rocks.add(p); bars.add(p)
                elif c == "pt":
                    player = p; traps.add(p)
                elif c == "&":
                    player, has_key = p, True; buttons.add(p)
                # 'f' (piso) no requiere nada
        if button_bar is None:
            button_bar = {}
        if len(buttons) == 1 and len(bars) == 1 and not button_bar:
            button_bar = {next(iter(buttons)): next(iter(bars))}
        start = State(player, has_key, frozenset(rocks), frozenset(diamonds),
                      frozenset(keys), frozenset(doors), frozenset(holes),
                      frozenset(active))
        return Level(level_id, len(grid), len(grid[0]), frozenset(solid), goal,
                     frozenset(traps), frozenset(buttons), frozenset(bars),
                     dict(button_bar), start)

    def with_button_map(self, button_bar: dict) -> "Level":
        return Level(self.id, self.rows, self.cols, self.solid, self.goal, self.traps,
                     self.buttons, self.bars, dict(button_bar), self.start)

    # --------------------------------------------------------------- dynamics
    def in_bounds(self, p: Pos) -> bool:
        return 0 <= p[0] < self.rows and 0 <= p[1] < self.cols

    def closed_bars(self, s: State) -> frozenset:
        """Rejas cerradas: aquellas cuyo boton no esta presionado (o es desconocido)."""
        closed = []
        for bar in self.bars:
            b = self.bar_button.get(bar)
            if b is None or not (b == s.player or b in s.rocks):
                closed.append(bar)
        return frozenset(closed)

    def _rock_can_enter(self, p: Pos, s: State, closed: frozenset) -> bool:
        return (self.in_bounds(p) and p not in self.solid and p not in s.rocks
                and p not in s.doors and p not in closed and p not in s.active_traps
                and not (p == self.goal and s.diamonds))

    def step(self, s: State, a: str) -> Optional[State]:
        """Aplica la accion `a` (U/D/L/R). Devuelve None si el movimiento es invalido."""
        dy, dx = ACTIONS[a]
        py, px = s.player
        n = (py + dy, px + dx)
        if not self.in_bounds(n) or n in self.solid or n in s.holes or n in s.active_traps:
            return None
        closed = self.closed_bars(s)
        if n in closed:
            return None
        rocks, holes, doors, has_key = s.rocks, s.holes, s.doors, s.has_key
        if n in s.doors:
            if not has_key:
                return None
            doors = doors - {n}
            has_key = False
        elif n in s.rocks:
            r = (n[0] + dy, n[1] + dx)
            if r in holes:
                holes = holes - {r}
                rocks = rocks - {n}
            elif self._rock_can_enter(r, s, closed):
                rocks = (rocks - {n}) | {r}
            else:
                return None
        elif n == self.goal and s.diamonds:
            return None

        diamonds, keys = s.diamonds, s.keys
        if n in diamonds:
            diamonds = diamonds - {n}
        if n in keys and not has_key:
            keys = keys - {n}
            has_key = True
        active = s.active_traps
        if s.player in self.traps and s.player not in active:
            active = active | {s.player}
        return State(n, has_key, rocks, diamonds, keys, doors, holes, active)

    def successors(self, s: State):
        for a in "UDLR":
            ns = self.step(s, a)
            if ns is not None:
                yield a, ns

    def is_goal(self, s: State) -> bool:
        return s.player == self.goal and not s.diamonds

    def run(self, plan: str, s: Optional[State] = None) -> tuple[State, int]:
        """Ejecuta un plan; se detiene en el primer movimiento invalido.
        Devuelve (estado final, numero de movimientos validos ejecutados)."""
        s = s or self.start
        for i, a in enumerate(plan):
            ns = self.step(s, a)
            if ns is None:
                return s, i
            s = ns
        return s, len(plan)

    # ---------------------------------------------------------------- display
    def render(self, s: State) -> str:
        """Mapa ASCII legible (una letra por celda) para humanos y para el LLM."""
        closed = self.closed_bars(s)
        out = []
        for i in range(self.rows):
            row = []
            for j in range(self.cols):
                p = (i, j)
                if p == s.player:
                    c = "@"
                elif p in s.rocks:
                    c = "R"
                elif p in self.solid:
                    c = "#"
                elif p in s.diamonds:
                    c = "*"
                elif p in s.keys:
                    c = "k"
                elif p in s.doors:
                    c = "D"
                elif p in s.holes:
                    c = "O"
                elif p in s.active_traps:
                    c = "X"
                elif p in self.traps:
                    c = "t"
                elif p in self.bars:
                    c = "|" if p in closed else "_"
                elif p in self.buttons:
                    c = "b"
                elif p == self.goal:
                    c = "G"
                else:
                    c = "."
                row.append(c)
            out.append("".join(row))
        return "\n".join(out)

    def crop_bounds(self) -> tuple[int, int, int, int]:
        """Filas/columnas que no son pared en su totalidad (para mostrar mapas compactos)."""
        rows = [i for i in range(self.rows) if any((i, j) not in self.solid for j in range(self.cols))]
        cols = [j for j in range(self.cols) if any((i, j) not in self.solid for i in range(self.rows))]
        return min(rows), max(rows), min(cols), max(cols)


RENDER_LEGEND = (
    "@ jugador, # pared/lava, . piso, * diamante, G meta, R roca, O hoyo, "
    "k llave, D puerta, t trampa (se vuelve X solida al salir de ella), X trampa activada, "
    "b boton, | reja cerrada, _ reja abierta"
)
