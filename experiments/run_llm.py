"""Experimentos con los agentes LLM (Claude).

Requiere credenciales de Anthropic (una de las dos):
    ant auth login
    export ANTHROPIC_API_KEY=...

Uso:
    # prueba sin costo con el cliente simulado
    python -m experiments.run_llm --dry-run --levels 1 3 5

    # experimento real (estima el costo antes de empezar y pide confirmacion)
    python -m experiments.run_llm --agents planner direct --levels 1-20 --reps 1
    python -m experiments.run_llm --model claude-sonnet-5-5 --effort low ...

Escribe results/llm.csv (una fila por episodio) y results/llm_traces/*.json
(la traza completa de decisiones, util para el analisis cualitativo del articulo).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from experiments.run_benchmark import RESULTS, build_levels  # noqa: E402
from lab.llm_agent import DEFAULT_EFFORT, DEFAULT_MODEL, LLMDirectAgent, LLMPlannerAgent  # noqa: E402
from lab.mock_client import MockAnthropic  # noqa: E402

AGENTS = {"planner": LLMPlannerAgent, "direct": LLMDirectAgent}


def parse_levels(tokens: list[str]) -> list[int]:
    out = []
    for t in tokens:
        if "-" in t:
            a, b = map(int, t.split("-"))
            out += list(range(a, b + 1))
        else:
            out.append(int(t))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agents", nargs="+", default=["planner", "direct"], choices=list(AGENTS))
    ap.add_argument("--levels", nargs="+", default=["1-20"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--start-rep", type=int, default=0, help="indice de la primera repeticion")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default=DEFAULT_EFFORT, choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--max-turns", type=int, default=60)
    ap.add_argument("--dry-run", action="store_true", help="usa el cliente simulado (sin API, sin costo)")
    ap.add_argument("--yes", action="store_true", help="no pedir confirmacion")
    ap.add_argument("--max-cost", type=float, default=None,
                    help="detiene el experimento si el costo acumulado (USD) supera este valor")
    ap.add_argument("--out", default="llm.csv")
    args = ap.parse_args()

    levels = build_levels()
    wanted = [l for l in parse_levels(args.levels) if l in levels]
    n_eps = len(wanted) * len(args.agents) * args.reps
    if not args.dry_run and not args.yes:
        # ~2k tokens de entrada nuevos y ~1-3k de salida (con razonamiento) por turno
        print(f"{n_eps} episodios, hasta {args.max_turns} turnos c/u, modelo {args.model}, effort {args.effort}.")
        print("Costo tipico estimado: US$0.05-0.20 por turno con Opus; revisa results/llm.csv al avanzar.")
        if input("Continuar? [s/N] ").strip().lower() not in ("s", "si", "y", "yes"):
            return

    client = MockAnthropic() if args.dry_run else None
    os.makedirs(os.path.join(RESULTS, "llm_traces"), exist_ok=True)
    out_path = os.path.join(RESULTS, args.out if not args.dry_run else "llm_dryrun.csv")
    fields = ["agent", "level", "rep", "model", "effort", "status", "length", "turns", "tool_calls",
              "undos", "invalid_actions", "input_tokens", "output_tokens", "cache_read_tokens",
              "cache_write_tokens", "cost_usd", "seconds"]
    new_file = not os.path.exists(out_path)
    with open(out_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            w.writeheader()
        total = 0.0
        for rep in range(args.start_rep, args.start_rep + args.reps):
            for lid in wanted:
                for name in args.agents:
                    if args.max_cost is not None and total >= args.max_cost:
                        print(f"Tope de costo alcanzado (${total:.2f} >= ${args.max_cost}); deteniendo.")
                        print(f"-> {out_path}")
                        return
                    agent = AGENTS[name](levels[lid], client=client, model=args.model,
                                         effort=args.effort, max_turns=args.max_turns)
                    r = agent.run()
                    cost = r.cost_usd()
                    total += cost
                    w.writerow(dict(agent=r.agent, level=lid, rep=rep, model=r.model, effort=args.effort,
                                    status=r.status, length=r.length, turns=r.turns,
                                    tool_calls=r.tool_calls, undos=r.undos,
                                    invalid_actions=r.invalid_actions, input_tokens=r.input_tokens,
                                    output_tokens=r.output_tokens, cache_read_tokens=r.cache_read_tokens,
                                    cache_write_tokens=r.cache_write_tokens, cost_usd=round(cost, 4),
                                    seconds=round(r.seconds, 1)))
                    f.flush()
                    tag = "dry" if args.dry_run else args.model
                    with open(os.path.join(RESULTS, "llm_traces", f"{tag}_{r.agent}_L{lid}_r{rep}.json"),
                              "w", encoding="utf-8") as tf:
                        json.dump({"plan": r.plan, "trace": r.trace}, tf, ensure_ascii=False, indent=1, default=str)
                    print(f"nivel {lid:2d} {r.agent:12s} rep {rep}: {r.status:10s} len={r.length} "
                          f"turnos={r.turns} costo=${cost:.3f} (acumulado ${total:.2f})", flush=True)
    print(f"-> {out_path}")


if __name__ == "__main__":
    main()
