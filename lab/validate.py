"""Validacion cruzada: el entorno headless vs. el modelo original (app/logic/game).

Para cada plan encontrado en `lab.env`, lo reproduce paso a paso en el
`GameState` original y verifica que (1) la posicion del jugador coincida en cada
paso y (2) el plan termine en la meta en ambos modelos. Asi justificamos que los
resultados experimentales aplican al modelo del agente original.

Uso:  python -m lab.validate
"""
from __future__ import annotations

import os
import sys

from lab.env import ACTION_NAMES, Level
from lab.heuristics import RelaxedDistances, h_admissible
from lab.levels import ROOT, load_ascii_levels, load_button_maps
from lab.search import best_first


def original_state(grid, button_bar):
    sys.path.insert(0, ROOT)
    from app.logic.game.game_builder import GameBuilder
    b = GameBuilder([row[:] for row in grid], dict(button_bar or {}))
    b.setup()
    return b.build()


def replay_in_original(grid, button_bar, plan: str, level: Level) -> tuple[bool, int]:
    """Devuelve (llega_a_meta_en_original, primer_paso_divergente o -1)."""
    gs = original_state(grid, button_bar)
    s = level.start
    for i, a in enumerate(plan):
        gs = gs.mover_jugador(ACTION_NAMES[a])
        s = level.step(s, a)
        if s is None or gs._player.position != s.player:
            return False, i
    done = gs._player.position == gs._goal and not gs._diamonds
    return done, -1


def main(max_seconds: float = 20.0):
    grids, maps = load_ascii_levels(), load_button_maps()
    for lid, grid in grids.items():
        lv = Level.from_ascii(lid, grid, maps.get(lid))
        if len(lv.buttons) > 1 and len(lv.button_bar) < len(lv.buttons):
            print(f"Nivel {lid:2d}: mapeo boton->reja desconocido, se omite")
            continue
        D = RelaxedDistances(lv)
        r = best_first(lv, lambda s: h_admissible(lv, s, D), h_weight=3.0,
                       max_seconds=max_seconds)
        if not r.solved:
            print(f"Nivel {lid:2d}: sin plan ({r.status})")
            continue
        ok, div = replay_in_original(grid, lv.button_bar, r.plan, lv)
        msg = "OK" if ok else f"DIVERGE en paso {div}"
        print(f"Nivel {lid:2d}: plan de {r.length:3d} movs -> original: {msg}")


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
