"""Inferencia del mapeo boton -> reja en niveles con varios botones.

El agente original lo descubria interactuando con el juego real (pisar cada
boton, tomar captura y ver que reja se abrio). Offline no hay juego, asi que
formulamos una hipotesis por cada permutacion boton->reja y comprobamos con
busqueda cuales hacen el nivel resoluble. Un nivel bien disenado deberia tener
una unica hipotesis resoluble; si hay varias, el agente necesita explorar
(ver lab/explorer.py).

Uso:  python -m lab.button_mapping
"""
from __future__ import annotations

import itertools
import json

from lab.env import Level
from lab.heuristics import RelaxedDistances, h_admissible
from lab.levels import KNOWN_BUTTON_BARS, LEVELS_JSON, load_ascii_levels
from lab.search import best_first


def candidate_maps(level: Level):
    buttons, bars = sorted(level.buttons), sorted(level.bars)
    for perm in itertools.permutations(bars, len(buttons)):
        yield dict(zip(buttons, perm))


def solvable_maps(level: Level, max_nodes=600_000, max_seconds=60.0, weights=(3.0, 5.0)):
    """Para cada hipotesis devuelve (mapa, estado, longitud del plan)."""
    out = []
    for m in candidate_maps(level):
        lv = level.with_button_map(m)
        D = RelaxedDistances(lv)
        res = None
        for w in weights:
            res = best_first(lv, lambda s: h_admissible(lv, s, D), h_weight=w,
                             max_nodes=max_nodes, max_seconds=max_seconds)
            if res.solved:
                break
        out.append((m, res.status, res.length))
    return out


def main():
    grids = load_ascii_levels()
    inferred = {}
    for lid, grid in grids.items():
        lv = Level.from_ascii(lid, grid)
        if len(lv.buttons) <= 1:
            continue
        print(f"\nNivel {lid}: {len(lv.buttons)} botones")
        results = solvable_maps(lv)
        for m, st, ln in results:
            tag = " (conocido)" if KNOWN_BUTTON_BARS.get(lid) == m else ""
            print(f"  {m} -> {st} {ln if ln else ''}{tag}")
        ok = [m for m, st, _ in results if st == "solved"]
        if lid not in KNOWN_BUTTON_BARS and len(ok) == 1:
            inferred[str(lid)] = [[list(b), list(r)] for b, r in ok[0].items()]
            print(f"  => mapeo inferido (unica hipotesis resoluble)")
        elif lid not in KNOWN_BUTTON_BARS:
            print(f"  => ambiguo: {len(ok)} hipotesis resolubles")
    with open(LEVELS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    data["inferred_button_bars"] = inferred
    with open(LEVELS_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
