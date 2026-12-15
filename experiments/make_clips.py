"""Clips animados del nivel 14 para el video (MP4 1920x1080 + GIF).

Reproduce episodios ya ejecutados, sin llamar a la API:
  - LLM planificador: re-ejecuta las decisiones de la traza guardada (rep. 1),
    incluidos los `deshacer`, y comprueba que el plan coincide con el guardado.
  - LLM directo: re-ejecuta las llamadas `mover`/`reiniciar` de la traza (rep. 2).
  - Jerarquico y A*: se vuelven a resolver (son deterministas).

Uso:  python -m experiments.make_clips
Salida: results/clips/*.mp4 y *.gif  (requiere ffmpeg)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments.make_figures import C1, C2, C3, INK, INK2, draw_board, style  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from experiments.run_benchmark import RESULTS, build_levels  # noqa: E402
from lab.heuristics import RelaxedDistances, h_admissible  # noqa: E402
from lab.hierarchical import HierarchicalAgent, plan_subgoal  # noqa: E402
from lab.llm_agent import LLMPlannerAgent, LLMResult  # noqa: E402
from lab.search import best_first  # noqa: E402

LEVEL = 14
OUT = os.path.join(RESULTS, "clips")
TRACES = os.path.join(RESULTS, "llm_traces")
W, H, DPI = 1920, 1080, 100
FPS = 12                      # fotogramas renderizados por segundo
MOVE = 2                      # fotogramas por movimiento (6 mov/s)
OPTIMUM = 85


def sec(x: float) -> int:
    return max(1, round(x * FPS))


# ------------------------------------------------------------------ salida
class Writer:
    """Envia fotogramas RGBA a ffmpeg; repite el ultimo buffer sin redibujar."""

    def __init__(self, name: str):
        os.makedirs(OUT, exist_ok=True)
        self.mp4 = os.path.join(OUT, f"{name}.mp4")
        self.gif = os.path.join(OUT, f"{name}.gif")
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-r", "30", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", self.mp4],
            stdin=subprocess.PIPE)
        self.n = 0

    def frame(self, fig, times: int = 1):
        fig.canvas.draw()
        buf = bytes(fig.canvas.buffer_rgba())
        for _ in range(times):
            self.p.stdin.write(buf)
        self.n += times

    def close(self):
        self.p.stdin.close()
        self.p.wait()
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", self.mp4, "-vf",
             f"fps={FPS},scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];"
             "[b][p]paletteuse=dither=none", self.gif], check=True)
        print(f"-> {self.mp4}  ({self.n / FPS:.1f} s)\n-> {self.gif}")


def new_fig():
    return plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor="white")


def board_scale(ax, lv) -> float:
    """Factor para que marcadores/texto de draw_board crezcan con la celda."""
    r0, r1, c0, c1 = lv.crop_bounds()
    bb = ax.get_position()
    cell_in = min(bb.width * W / DPI / (c1 - c0 + 1.2), bb.height * H / DPI / (r1 - r0 + 1.2))
    return cell_in * 72 / 13.4          # 13.4 pt = celda en la Fig. 1 del articulo


def highlight(ax, p, color=INK):
    if p is not None:
        ax.add_patch(plt.Rectangle((p[1] - .5, -p[0] - .5), 1, 1, fill=False, ec=color,
                                   lw=4, ls=(0, (3, 1.5)), zorder=5))


def legend(fig, loc, ncol):
    m = dict(ls="none", markersize=16)
    h = [Line2D([], [], marker="o", color=INK, label="jugador", **m),
         Line2D([], [], marker="D", color=C1, label="diamante", **m),
         Line2D([], [], marker="o", color="#a0703c", label="roca", **m),
         Line2D([], [], marker="s", color="#3a3a3a", label="hoyo", **m),
         Line2D([], [], marker="v", color=C2, label="botón", **m),
         Line2D([], [], marker="_", color=C2, mew=6, label="reja", **m),
         Line2D([], [], marker="s", color=C3, label="puerta", **m),
         Line2D([], [], marker="$k$", color=C3, label="llave", **m),
         Line2D([], [], marker="$G$", color=INK, label="meta", **m)]
    fig.legend(handles=h, loc="lower left", bbox_to_anchor=loc, ncol=ncol, fontsize=15,
               frameon=False, handletextpad=0.3, columnspacing=1.2, labelcolor=INK2)


def nice(t: str) -> str:
    return t.replace("boton", "botón")


def states_of(lv, s, plan):
    out = [s]
    for a in plan:
        s = lv.step(s, a)
        out.append(s)
    return out


def wrap(t, n=46):
    return "\n".join(textwrap.wrap(t, n))


def start_summary(lv) -> str:
    s = lv.start
    return wrap(f"Estado inicial: {len(s.diamonds)} diamantes, {len(lv.closed_bars(s))} rejas cerradas, "
                f"{len(s.holes)} hoyo(s), {len(s.keys)} llave(s) y {len(s.doors)} puerta(s).", 50)


# ----------------------------------------------------------- panel de texto
def single_frame(fig, lv, s, title, subtitle, lines, target=None, banner=None, footer=""):
    """Tablero a la izquierda y panel de texto a la derecha."""
    fig.clf()
    ax = fig.add_axes([0.02, 0.04, 0.44, 0.92])
    draw_board(ax, lv, s, scale=board_scale(ax, lv))
    highlight(ax, target)
    tx = fig.add_axes([0.49, 0.04, 0.49, 0.92]); tx.axis("off")
    tx.text(0, 1, title, fontsize=34, weight="bold", color=INK, va="top")
    tx.text(0, .925, subtitle, fontsize=17, color=INK2, va="top")
    y = .80
    for txt, kw in lines:
        kw = dict(kw)
        t = tx.text(0, y, txt, va="top", color=kw.pop("color", INK), **kw)
        y -= t.get_fontsize() * 0.0019 * (txt.count("\n") + 1) + 0.035
    if banner:
        txt, col = banner
        tx.text(0, .30, txt, fontsize=24, weight="bold", color="white", va="center",
                bbox=dict(boxstyle="round,pad=0.5", fc=col, ec="none"))
    if footer:
        tx.text(0, 0, footer, fontsize=13, color=INK2, va="bottom")
    legend(fig, (0.485, 0.075), 5)
    n_d = len(lv.start.diamonds)
    tx.text(1, 1, f"diamantes {n_d - len(s.diamonds)}/{n_d}", fontsize=18, color=INK2,
            va="top", ha="right")


def check(out: str, t: dict):
    """La re-ejecucion debe producir el mismo resultado que vio el modelo."""
    a, b = out.split("\n")[0], t["result"].split("\n")[0]
    assert a == b, f"turno {t['turn']}: {a!r} != {b!r}"


# ------------------------------------------------------------ 1. planner LLM
def clip_planner(lv, rep=0):
    """rep 0 = episodio piloto citado en el articulo (su traza no guarda el plan:
    se reconstruye y se coteja paso a paso con los resultados registrados)."""
    path = os.path.join(TRACES, f"claude-sonnet-5-5_llm_planner_L{LEVEL}_r{rep}.json")
    data = json.load(open(path))
    if isinstance(data, list):                          # formato del piloto
        data = {"plan": None, "trace": data}
    agent = LLMPlannerAgent(lv, client=object())       # sin cliente: no hay llamadas
    agent.initial_observation()
    res = LLMResult("llm_planner", LEVEL, "replay")
    trace, n_turns = data["trace"], len(data["trace"])
    title = "LLM planificador + A*"
    sub = "Claude Sonnet 5.5 elige la submeta y A* calcula los movimientos"
    foot = f"Episodio real (rep. {rep}) reproducido desde la traza guardada · dibujo propio del entorno"
    fig, w = new_fig(), Writer(f"L{LEVEL}_llm_planificador")
    stack, undos = [], 0          # pila de listas de estados por submeta
    s = lv.start

    def lines(turn, what, why, moves):
        return [(f"Turno {turn} de {n_turns}   ·   plan: {moves} movimientos   ·   deshacer: {undos}",
                 dict(fontsize=20, color=INK2)),
                (wrap(what, 44), dict(fontsize=26, weight="bold")),
                ("Razón del modelo:", dict(fontsize=18, color=INK2)),
                (wrap(f"«{why}»", 46), dict(fontsize=24, style="italic"))]

    single_frame(fig, lv, s, title, sub, [(start_summary(lv), dict(fontsize=22))], footer=foot)
    w.frame(fig, sec(2))
    for k, t in enumerate(trace, 1):
        moves_before = len(agent.plan())
        if t["tool"] == "ejecutar_submeta":
            sg, plan = agent._cands[t["input"]["id"]]
            check(agent.execute(t["tool"], t["input"], res)[0], t)
            seq = states_of(lv, s, plan)
            stack.append(seq)
            what = "Submeta: " + nice(sg.describe())
            for i, st in enumerate(seq[1:], 1):
                single_frame(fig, lv, st, title, sub, lines(k, what, t["input"]["razon"], moves_before + i),
                             target=sg.target, footer=foot)
                w.frame(fig, MOVE)
            w.frame(fig, max(sec(0.8) - MOVE * len(plan), sec(0.35)))
            s = seq[-1]
        else:   # deshacer: rebobina la submeta a doble velocidad
            check(agent.execute(t["tool"], t["input"], res)[0], t)
            undos += 1
            seq = stack.pop()
            ban = ("DESHACER", C2)
            first = trace[k - 2]["tool"] != "deshacer"
            for st in reversed(seq[:-1]):
                single_frame(fig, lv, st, title, sub,
                             lines(k, "Deshace la última submeta", t["input"]["razon"], len(agent.plan())),
                             banner=ban, footer=foot)
                w.frame(fig, 1)
            w.frame(fig, sec(3.0 if first else 0.3))
            s = seq[0]
    assert data["plan"] in (None, agent.plan()) and lv.is_goal(s)
    single_frame(fig, lv, s, title, sub,
                 [(f"Nivel completado en {len(agent.plan())} movimientos", dict(fontsize=30, weight="bold")),
                  (f"Óptimo (A*): {OPTIMUM}.  {undos} submetas deshechas en {n_turns} turnos.",
                   dict(fontsize=22, color=INK2))],
                 banner=("RESUELTO", "#2e7d32"), footer=foot)
    w.frame(fig, sec(3))
    w.close(); plt.close(fig)
    return agent.plan()


# ------------------------------------------------------------- 2. LLM directo
def clip_direct(lv, rep=2):
    path = os.path.join(TRACES, f"claude-sonnet-5-5_llm_direct_L{LEVEL}_r{rep}.json")
    data = json.load(open(path))
    trace = data["trace"]
    title = "LLM directo"
    sub = "Claude Sonnet 5.5 escribe las secuencias de movimientos (U, D, L, R)"
    foot = f"Episodio real (rep. {rep}) reproducido desde la traza guardada · dibujo propio del entorno"
    fig, w = new_fig(), Writer(f"L{LEVEL}_llm_directo")
    s, plan = lv.start, ""
    single_frame(fig, lv, s, title, sub, [("Sin A*: el modelo propone los movimientos y el "
                                             "simulador le devuelve el mapa.", dict(fontsize=22))],
                 footer=foot)
    w.frame(fig, sec(2))
    for k, t in enumerate(trace, 1):
        head = f"Llamada {k} de {len(trace)}"
        if t["tool"] == "reiniciar":
            single_frame(fig, lv, lv.start, title, sub,
                         [(head, dict(fontsize=20, color=INK2)),
                          ("Reinicia el nivel y descarta 20 movimientos", dict(fontsize=26, weight="bold"))],
                         banner=("REINICIAR", C2), footer=foot)
            w.frame(fig, sec(2.5))
            s, plan = lv.start, ""
            continue
        seqs = t["input"]["secuencia"]
        for i, a in enumerate(seqs, 1):
            ns = lv.step(s, a)
            assert ns is not None
            s, plan = ns, plan + a
            shown = seqs[:i] + "·" + seqs[i:] if i < len(seqs) else seqs
            single_frame(fig, lv, s, title, sub,
                         [(f"{head}   ·   plan: {len(plan)} movimientos", dict(fontsize=20, color=INK2)),
                          (f"mover ({len(seqs)} movimientos):", dict(fontsize=24, weight="bold")),
                          ("\n".join(textwrap.wrap(shown, 20)), dict(fontsize=30, family="monospace"))],
                         footer=foot)
            w.frame(fig, MOVE)
        w.frame(fig, sec(0.6))
    assert plan == data["plan"] and lv.is_goal(s)
    single_frame(fig, lv, s, title, sub,
                 [(f"Nivel completado en {len(plan)} movimientos", dict(fontsize=30, weight="bold")),
                  (f"Óptimo (A*): {OPTIMUM}.  Un reinicio en {len(trace)} llamadas.",
                   dict(fontsize=22, color=INK2))],
                 banner=("RESUELTO", "#2e7d32"), footer=foot)
    w.frame(fig, sec(3))
    w.close(); plt.close(fig)
    return plan


# ------------------------------------------------------------- 3. jerarquico
def clip_hierarchical(lv):
    ag = HierarchicalAgent(lv, max_seconds=60)
    r = ag.solve()
    D = RelaxedDistances(lv)
    title = "Agente jerárquico"
    sub = "Elige submetas en orden voraz con backtracking; A* resuelve cada una"
    foot = "Plan determinista recalculado con el agente del proyecto · dibujo propio del entorno"
    stat = (f"Antes de mover: {r.backtracks} retrocesos internos y "
            f"{r.low_level_expanded / 1000:.0f} mil nodos expandidos")
    fig, w = new_fig(), Writer(f"L{LEVEL}_jerarquico")
    s, plan = lv.start, ""
    single_frame(fig, lv, s, title, sub, [(stat, dict(fontsize=22))], footer=foot)
    w.frame(fig, sec(2.5))
    for k, sg in enumerate(r.subgoals, 1):
        p = plan_subgoal(lv, s, sg, D, ag.low_max_nodes, protect=ag.protect).plan
        seq = states_of(lv, s, p)
        for i, st in enumerate(seq[1:], 1):
            single_frame(fig, lv, st, title, sub,
                         [(f"Submeta {k} de {len(r.subgoals)}   ·   plan: {len(plan) + i} movimientos",
                           dict(fontsize=20, color=INK2)),
                          (wrap(nice(sg.describe()).capitalize(), 44), dict(fontsize=26, weight="bold")),
                          (stat, dict(fontsize=18, color=INK2))],
                         target=sg.target, footer=foot)
            w.frame(fig, MOVE)
        w.frame(fig, max(sec(0.8) - MOVE * len(p), sec(0.35)))
        s, plan = seq[-1], plan + p
    assert plan == r.plan and lv.is_goal(s)
    single_frame(fig, lv, s, title, sub,
                 [(f"Nivel completado en {len(plan)} movimientos", dict(fontsize=30, weight="bold")),
                  (f"Óptimo (A*): {OPTIMUM}.  {len(r.subgoals)} submetas.", dict(fontsize=22, color=INK2))],
                 banner=("RESUELTO", "#2e7d32"), footer=foot)
    w.frame(fig, sec(3))
    w.close(); plt.close(fig)
    return plan


# --------------------------------------------------------------- 4. carrera
def clip_race(lv, plans: dict):
    fig, w = new_fig(), Writer(f"L{LEVEL}_carrera")
    seqs = {k: states_of(lv, lv.start, p) for k, p in plans.items()}
    n = max(len(p) for p in plans.values())
    n_d = len(lv.start.diamonds)

    def draw(t):
        fig.clf()
        fig.text(.5, .965, f"Nivel {LEVEL}: el mismo problema, cuatro agentes", ha="center", va="top",
                 fontsize=32, weight="bold", color=INK)
        fig.text(.5, .905, f"Movimiento {min(t, n)}", ha="center", va="top", fontsize=20, color=INK2)
        for i, (name, seq) in enumerate(seqs.items()):
            x0 = .02 + i * .245
            ax = fig.add_axes([x0, .18, .225, .65])
            st = seq[min(t, len(seq) - 1)]
            draw_board(ax, lv, st, scale=board_scale(ax, lv))
            fig.text(x0 + .1125, .80, name, ha="center", va="center", fontsize=22, weight="bold", color=INK)
            done = t >= len(seq) - 1
            msg = (f"Meta en {len(seq) - 1} movimientos" if done
                   else f"{min(t, len(seq) - 1)} mov. · diamantes {n_d - len(st.diamonds)}/{n_d}")
            fig.text(x0 + .1125, .185, msg, ha="center", va="center", fontsize=20,
                     color="white" if done else INK2, weight="bold" if done else "normal",
                     bbox=dict(boxstyle="round,pad=0.4", fc="#2e7d32", ec="none") if done else None)
        legend(fig, (0.21, 0.035), 9)
        fig.text(.5, .015, "Planes reales de cada agente reproducidos en el simulador del proyecto · "
                 "dibujo propio del entorno", ha="center", fontsize=13, color=INK2)

    draw(0); w.frame(fig, sec(2))
    for t in range(1, n + 1):
        draw(t); w.frame(fig, MOVE)
    w.frame(fig, sec(4))
    w.close(); plt.close(fig)


def main():
    style()
    lv = build_levels()[LEVEL]
    D = RelaxedDistances(lv)
    opt = best_first(lv, lambda s: h_admissible(lv, s, D), max_nodes=2_000_000, max_seconds=60).plan
    assert len(opt) == OPTIMUM
    p_plan = clip_planner(lv)
    d_plan = clip_direct(lv)
    h_plan = clip_hierarchical(lv)
    clip_race(lv, {"A* (óptimo)": opt, "LLM planificador": p_plan,
                   "Jerárquico": h_plan, "LLM directo": d_plan})


if __name__ == "__main__":
    main()
