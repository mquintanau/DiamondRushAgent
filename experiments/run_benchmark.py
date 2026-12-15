"""Benchmark de agentes clasicos sobre los 20 niveles de Diamond Rush.

Experimentos (cada uno escribe un CSV en results/):
  search       Busqueda plana vs. agente jerarquico (exito, longitud, nodos, tiempo).
  ablation     Ablacion del agente jerarquico (que componente aporta que).
  exploration  Agentes con creencia sobre el mapeo boton->reja (niveles multi-boton).

Uso:
  python -m experiments.run_benchmark --exp all --time-limit 60 --workers 8
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lab.env import Level  # noqa: E402
from lab.explorer import all_maps, evaluate_level  # noqa: E402
from lab.heuristics import RelaxedDistances, h_admissible, h_original  # noqa: E402
from lab.hierarchical import HierarchicalAgent, portfolio_solve  # noqa: E402
from lab.levels import ROOT, load_ascii_levels, load_button_maps  # noqa: E402
from lab.search import bfs, best_first  # noqa: E402

RESULTS = os.path.join(ROOT, "results")
MAX_NODES = 2_000_000

SEARCH_ALGOS = ["bfs", "astar", "wastar2", "wastar5", "greedy_orig", "greedy_adm",
                "hierarchical", "portfolio"]
ABLATIONS = {
    "full": {},
    "no_protection": {"protect": False},
    "no_backtracking": {"backtracking": False},
    "no_dead_end_check": {"dead_end_check": False},
    "no_rock_choice": {"rocks_per_target": 0},
}


def build_levels(full_observability_only: bool = True) -> dict[int, Level]:
    grids, maps = load_ascii_levels(), load_button_maps()
    out = {}
    for lid, g in grids.items():
        lv = Level.from_ascii(lid, g, maps.get(lid))
        ambiguous = len(lv.buttons) > len(lv.button_bar)
        if full_observability_only and ambiguous:
            continue
        out[lid] = lv
    return out


def _verify(lv: Level, plan) -> bool:
    return plan is not None and lv.is_goal(lv.run(plan)[0])


def run_search_job(args):
    lid, algo, tl = args
    lv = build_levels()[lid]
    D = RelaxedDistances(lv)
    h_adm = lambda s: h_admissible(lv, s, D)  # noqa: E731
    t0 = time.perf_counter()
    if algo == "bfs":
        r = bfs(lv, max_nodes=MAX_NODES, max_seconds=tl)
    elif algo == "astar":
        r = best_first(lv, h_adm, max_nodes=MAX_NODES, max_seconds=tl)
    elif algo == "wastar2":
        r = best_first(lv, h_adm, h_weight=2.0, max_nodes=MAX_NODES, max_seconds=tl)
    elif algo == "wastar5":
        r = best_first(lv, h_adm, h_weight=5.0, max_nodes=MAX_NODES, max_seconds=tl)
    elif algo == "greedy_orig":
        r = best_first(lv, lambda s: h_original(lv, s), g_weight=0.0, max_nodes=MAX_NODES, max_seconds=tl)
    elif algo == "greedy_adm":
        r = best_first(lv, h_adm, g_weight=0.0, max_nodes=MAX_NODES, max_seconds=tl)
    elif algo == "hierarchical":
        a = HierarchicalAgent(lv, max_seconds=tl, max_low_expanded=MAX_NODES * 5).solve()
        return dict(level=lid, algo=algo, status=a.status, length=a.length, expanded=a.low_level_expanded,
                    seconds=round(time.perf_counter() - t0, 3), valid=_verify(lv, a.plan),
                    subgoals=len(a.subgoals), backtracks=a.backtracks)
    elif algo == "portfolio":
        a = portfolio_solve(lv, max_seconds=tl, D=D)
        return dict(level=lid, algo=algo, status=a.status, length=a.length, expanded=a.low_level_expanded,
                    seconds=round(time.perf_counter() - t0, 3), valid=_verify(lv, a.plan),
                    subgoals=len(a.subgoals), backtracks=a.backtracks)
    else:
        raise ValueError(algo)
    return dict(level=lid, algo=algo, status=r.status, length=r.length, expanded=r.expanded,
                seconds=round(time.perf_counter() - t0, 3), valid=_verify(lv, r.plan),
                subgoals="", backtracks="")


def run_ablation_job(args):
    lid, name, tl = args
    lv = build_levels()[lid]
    t0 = time.perf_counter()
    a = HierarchicalAgent(lv, max_seconds=tl, max_low_expanded=MAX_NODES * 5, **ABLATIONS[name]).solve()
    return dict(level=lid, variant=name, status=a.status, length=a.length,
                expanded=a.low_level_expanded, low_level_calls=a.low_level_calls,
                backtracks=a.backtracks, dead_ends=a.dead_ends,
                seconds=round(time.perf_counter() - t0, 3), valid=_verify(lv, a.plan))


def run_exploration_job(lid):
    lv = build_levels(full_observability_only=False)[lid]
    lv = Level.from_ascii(lid, load_ascii_levels()[lid])  # sin mapeo: el agente no lo conoce
    rows = []
    n_hyp = len(all_maps(lv))
    for r in evaluate_level(lv):
        rows.append(dict(level=lid, hypotheses=n_hyp, strategy=r.strategy,
                         true_map=";".join(f"{b}->{bar}" for b, bar in r.true_map),
                         solved=r.solved, moves=r.moves, final_plan=r.final_plan,
                         resets=r.resets, probes=r.probes, replans=r.replans,
                         belief_trace="-".join(map(str, r.belief_trace))))
    return rows


def write_csv(name, rows):
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"-> {path} ({len(rows)} filas)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default="all", choices=["search", "ablation", "exploration", "all"])
    ap.add_argument("--time-limit", type=float, default=60.0)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    levels = sorted(build_levels())
    with Pool(args.workers) as pool:
        if args.exp in ("search", "all"):
            jobs = [(l, a, args.time_limit) for l in levels for a in SEARCH_ALGOS]
            rows = []
            for row in pool.imap_unordered(run_search_job, jobs):
                rows.append(row)
                print(f"  search  nivel {row['level']:2d} {row['algo']:12s} {row['status']:10s} "
                      f"len={row['length']} t={row['seconds']}s", flush=True)
            write_csv("search.csv", sorted(rows, key=lambda r: (r["level"], SEARCH_ALGOS.index(r["algo"]))))
        if args.exp in ("ablation", "all"):
            jobs = [(l, v, args.time_limit) for l in levels for v in ABLATIONS]
            rows = []
            for row in pool.imap_unordered(run_ablation_job, jobs):
                rows.append(row)
                print(f"  ablation nivel {row['level']:2d} {row['variant']:18s} {row['status']}", flush=True)
            write_csv("ablation.csv", sorted(rows, key=lambda r: (r["level"], list(ABLATIONS).index(r["variant"]))))
        if args.exp in ("exploration", "all"):
            multi = [l for l, lv in build_levels(False).items() if len(lv.buttons) > 1]
            rows = []
            for part in pool.imap_unordered(run_exploration_job, multi):
                rows.extend(part)
                print(f"  exploration nivel {part[0]['level']} listo", flush=True)
            write_csv("exploration.csv", sorted(rows, key=lambda r: (r["level"], r["true_map"], r["strategy"])))


if __name__ == "__main__":
    main()
