"""Demo en vivo: resuelve un nivel con un agente y anima la solucion en la terminal.

Ejemplos:
  python -m experiments.demo --level 14 --agent astar
  python -m experiments.demo --level 14 --agent hier
  python -m experiments.demo --level 14 --agent llm-planner          # reproduce la traza guardada (sin API)
  python -m experiments.demo --level 14 --agent llm-planner --live   # llamada real a Claude (~US$0.15)

Agentes: bfs, astar, wastar, greedy (heuristica del repo original), hier,
         llm-planner, llm-direct.
Controles: Ctrl+C detiene la animacion.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments.run_benchmark import RESULTS, build_levels  # noqa: E402
from lab.heuristics import RelaxedDistances, h_admissible, h_original  # noqa: E402
from lab.hierarchical import HierarchicalAgent  # noqa: E402
from lab.search import best_first, bfs  # noqa: E402

# Colores ANSI por simbolo de Level.render
COL = {"@": "\033[1;97;45m", "*": "\033[1;96m", "R": "\033[33m", "O": "\033[1;30;47m",
       "b": "\033[91m", "|": "\033[1;91m", "_": "\033[2;91m", "D": "\033[1;92m", "k": "\033[1;92m",
       "G": "\033[1;93m", "#": "\033[2;37m", "t": "\033[35m", "X": "\033[1;35m", ".": "\033[2;90m"}
RESET, CLEAR = "\033[0m", "\033[H\033[2J"
LEYENDA = ("@ jugador  * diamante  R roca  O hoyo  b boton  | reja  D puerta  k llave  "
           "G meta  t trampa  # pared")


def board(lv, s) -> str:
    r0, r1, c0, c1 = lv.crop_bounds()
    lines = lv.render(s).split("\n")[r0:r1 + 1]
    return "\n".join("  " + "".join(COL.get(c, "") + c + " " + RESET for c in ln[c0:c1 + 1])
                     for ln in lines)


def solve(lv, agent: str, live: bool, rep: int, limit: float):
    D = RelaxedDistances(lv)
    h = lambda s: h_admissible(lv, s, D)  # noqa: E731
    t0 = time.perf_counter()
    if agent == "bfs":
        r = bfs(lv, max_seconds=limit)
        info = f"{r.expanded:,} nodos expandidos"
    elif agent in ("astar", "wastar", "greedy"):
        if agent == "greedy":
            r = best_first(lv, lambda s: h_original(lv, s), g_weight=0, max_seconds=limit)
        else:
            r = best_first(lv, h, h_weight=2.0 if agent == "wastar" else 1.0,
                           max_nodes=2_000_000, max_seconds=limit)
        info = f"{r.expanded:,} nodos expandidos"
    elif agent == "hier":
        r = HierarchicalAgent(lv, max_seconds=limit).solve()
        info = (f"{len(r.subgoals)} submetas, {r.backtracks} retrocesos, "
                f"{r.low_level_expanded:,} nodos en A*")
    else:
        kind = "planner" if agent == "llm-planner" else "direct"
        if live:
            from lab.llm_agent import LLMDirectAgent, LLMPlannerAgent
            cls = LLMPlannerAgent if kind == "planner" else LLMDirectAgent
            r = cls(lv, verbose=True).run()
            info = f"{r.turns} turnos, {r.undos} deshacer, US${r.cost_usd():.3f}"
        else:
            path = os.path.join(RESULTS, "llm_traces", f"claude-sonnet-5-5_llm_{kind}_L{lv.id}_r{rep}.json")
            data = json.load(open(path))
            if isinstance(data, list) or not data.get("plan"):
                sys.exit(f"La traza {os.path.basename(path)} no guarda el plan; prueba con --rep 1.")

            class R:  # resultado minimo con el plan guardado
                plan, status = data["plan"], "solved"
            r = R()
            info = f"traza guardada (rep. {rep}), sin llamar a la API"
    return r, info, time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--level", type=int, default=14)
    ap.add_argument("--agent", default="astar",
                    choices=["bfs", "astar", "wastar", "greedy", "hier", "llm-planner", "llm-direct"])
    ap.add_argument("--speed", type=float, default=8.0, help="movimientos por segundo")
    ap.add_argument("--live", action="store_true", help="agentes LLM: llamar a Claude en vez de reproducir")
    ap.add_argument("--rep", type=int, default=1, help="repeticion de la traza LLM a reproducir")
    ap.add_argument("--time-limit", type=float, default=60.0)
    args = ap.parse_args()

    levels = build_levels()
    if args.level not in levels:
        sys.exit(f"Nivel {args.level} no disponible: {sorted(levels)}")
    lv = levels[args.level]
    lv.id = args.level

    print(CLEAR + f"Nivel {args.level} · agente {args.agent}\n\n" + board(lv, lv.start) + "\n\n" + LEYENDA)
    print("\nResolviendo...", flush=True)
    r, info, secs = solve(lv, args.agent, args.live, args.rep, args.time_limit)
    if not r.plan:
        sys.exit(f"Sin solucion ({r.status}) en {secs:.1f} s · {info}")
    print(f"Plan de {len(r.plan)} movimientos en {secs:.1f} s · {info}")
    input("Enter para animar la solucion...")

    s, dt = lv.start, 1.0 / args.speed
    try:
        for i, a in enumerate(r.plan, 1):
            s = lv.step(s, a)
            print(CLEAR + f"Nivel {args.level} · agente {args.agent} · movimiento {i}/{len(r.plan)} "
                  f"· diamantes restantes {len(s.diamonds)}\n\n" + board(lv, s) + "\n\n" + LEYENDA, flush=True)
            time.sleep(dt)
    except KeyboardInterrupt:
        print("\nDetenido.")
        return
    print("\n" + ("NIVEL COMPLETADO" if lv.is_goal(s) else "El plan no llega a la meta")
          + f" en {len(r.plan)} movimientos.")


if __name__ == "__main__":
    main()
