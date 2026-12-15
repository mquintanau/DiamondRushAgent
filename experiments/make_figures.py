"""Genera tablas y figuras del articulo a partir de results/*.csv.

Uso:  python -m experiments.make_figures
Salida: results/figures/*.png (+ .pdf) y results/tables.md
"""
from __future__ import annotations

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments.run_benchmark import RESULTS  # noqa: E402

FIG = os.path.join(RESULTS, "figures")

# Paleta categorica validada (slots 1-3 en orden fijo; pasan CVD en todos los pares)
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

ALGO_LABEL = {
    "bfs": "BFS", "astar": "A*", "wastar2": "WA* (w=2)", "wastar5": "WA* (w=5)",
    "greedy_orig": "Greedy + h original", "greedy_adm": "Greedy + h admisible",
    "hierarchical": "Jerárquico", "portfolio": "Portafolio",
}
STRAT_LABEL = {"probe_reset": "Sondear y reiniciar (original)",
               "prior_probe": "Descartar irresolubles + sondear",
               "optimistic": "Optimista + replanificar"}


def style():
    plt.rcParams.update({
        "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
        "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "legend.frameon": False, "figure.dpi": 150, "savefig.bbox": "tight",
    })


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"))
    plt.close(fig)
    print(f"-> {FIG}/{name}.png")


def table_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(lines)


# ---------------------------------------------------------------- busqueda
def search_figures(md: list[str]):
    df = pd.read_csv(os.path.join(RESULTS, "search.csv"))
    df["solved"] = (df.status == "solved") & df.valid
    n_levels = df.level.nunique()

    # Longitud optima conocida (BFS/A* son optimos cuando resuelven)
    opt = df[df.algo.isin(["bfs", "astar"]) & df.solved].groupby("level").length.min()
    best = df[df.solved].groupby("level").length.min()
    df["ref_len"] = df.level.map(opt).fillna(df.level.map(best))
    df["gap_pct"] = 100 * (df.length / df.ref_len - 1)

    # Tabla resumen por algoritmo
    g = df.groupby("algo")
    summ = pd.DataFrame({
        "Algoritmo": [ALGO_LABEL[a] for a in g.groups],
        "Resueltos": [f"{int(g.get_group(a).solved.sum())}/{n_levels}" for a in g.groups],
        "Nodos (mediana)": [f"{int(g.get_group(a).expanded.median()):,}" for a in g.groups],
        "Tiempo medio resueltos (s)": [f"{g.get_group(a)[g.get_group(a).solved].seconds.mean():.2f}" for a in g.groups],
        "Exceso sobre optimo (%)": [
            f"{(lambda x: x[x.solved & x.level.isin(opt.index)].gap_pct.mean())(g.get_group(a)):.1f}"
            for a in g.groups],
    })
    order = [ALGO_LABEL[a] for a in ALGO_LABEL if a in g.groups]
    summ = summ.set_index("Algoritmo").loc[order].reset_index()
    md += ["## Tabla 1. Busqueda plana vs. agente jerarquico", "",
           f"Presupuesto: 60 s y 2M nodos por corrida. {n_levels} niveles con mapeo boton-reja conocido.",
           "'Exceso sobre optimo' se calcula solo en niveles donde BFS/A* hallaron el optimo.", "",
           table_md(summ), ""]

    # Matriz de exito nivel x algoritmo
    piv = df.pivot(index="algo", columns="level", values="solved").loc[list(ALGO_LABEL)]
    lens = df.pivot(index="algo", columns="level", values="length").loc[list(ALGO_LABEL)]
    labels = dict(ALGO_LABEL)
    lp = os.path.join(RESULTS, "llm.csv")
    if os.path.exists(lp):  # filas LLM: longitud media de los episodios resueltos
        llm = pd.read_csv(lp)
        llm["ok"] = llm.status == "solved"
        for a, lab in (("llm_planner", "LLM planner + A* (media)"), ("llm_direct", "LLM directo (media)")):
            sub = llm[llm.agent == a]
            if sub.empty:
                continue
            g = sub.groupby("level")
            piv.loc[a] = g.ok.all().reindex(piv.columns).fillna(False)
            lens.loc[a] = sub[sub.ok].groupby("level").length.mean().round().reindex(piv.columns)
            labels[a] = lab
    fig, ax = plt.subplots(figsize=(7.2, 2.9 + 0.3 * (len(piv.index) - len(ALGO_LABEL))))
    ax.grid(False)
    for i, a in enumerate(piv.index):
        for j, lv in enumerate(piv.columns):
            ok = bool(piv.loc[a, lv])
            ax.add_patch(plt.Rectangle((j - 0.45, i - 0.45), 0.9, 0.9,
                                       color=C1 if ok else "#f2f2f2", lw=0))
            ax.text(j, i, f"{int(lens.loc[a, lv])}" if ok else "×", ha="center", va="center",
                    fontsize=6.5, color="white" if ok else INK2)
    ax.set_xlim(-0.6, len(piv.columns) - 0.4)
    ax.set_ylim(len(piv.index) - 0.4, -0.6)
    ax.set_xticks(range(len(piv.columns)), [str(c) for c in piv.columns])
    ax.set_yticks(range(len(piv.index)), [labels[a] for a in piv.index])
    ax.set_xlabel("Nivel")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Niveles resueltos (número = longitud de la solución; × = sin solución en el presupuesto)",
                 fontsize=8.5, color=INK, loc="left")
    save(fig, "fig1_exito_por_nivel")

    # Nodos expandidos (escala log) para 3 enfoques representativos
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    levels = sorted(df.level.unique())
    x = np.arange(len(levels))
    for (algo, c, m, dx) in [("astar", C1, "o", -0.18), ("greedy_orig", C2, "s", 0.0),
                             ("hierarchical", C3, "^", 0.18)]:
        sub = df[df.algo == algo].set_index("level").loc[levels]
        ok = sub.solved.values
        ax.scatter(x[ok] + dx, sub.expanded.values[ok], s=26, color=c, marker=m,
                   label=ALGO_LABEL[algo], edgecolor="white", linewidth=0.6, zorder=3)
        ax.scatter(x[~ok] + dx, sub.expanded.values[~ok], s=22, facecolor="white",
                   edgecolor=c, marker=m, linewidth=1.0, zorder=3)
    ax.set_yscale("log")
    ax.set_xticks(x, [str(l) for l in levels])
    ax.set_xlabel("Nivel")
    ax.set_ylabel("Nodos expandidos")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=8)
    ax.set_title("Esfuerzo de búsqueda (marcador hueco = falló dentro del presupuesto)",
                 fontsize=8.5, color=INK, loc="left", pad=22)
    save(fig, "fig2_nodos_expandidos")


# ---------------------------------------------------------------- ablacion
def ablation_figures(md: list[str]):
    df = pd.read_csv(os.path.join(RESULTS, "ablation.csv"))
    df["solved"] = (df.status == "solved") & df.valid
    names = {"full": "Agente completo", "no_protection": "Sin proteger botones",
             "no_backtracking": "Sin vuelta atrás", "no_dead_end_check": "Sin detectar callejones",
             "no_rock_choice": "Sin elegir roca concreta"}
    g = df.groupby("variant")
    tab = pd.DataFrame({
        "Variante": [names[v] for v in names],
        "Resueltos": [int(g.get_group(v).solved.sum()) for v in names],
        "Llamadas A* (mediana)": [int(g.get_group(v).low_level_calls.median()) for v in names],
        "Backtracks (total)": [int(g.get_group(v).backtracks.sum()) for v in names],
        "Tiempo total (s)": [round(g.get_group(v).seconds.sum(), 1) for v in names],
    })
    md += ["## Tabla 2. Ablacion del agente jerarquico", "", table_md(tab), ""]
    fig, ax = plt.subplots(figsize=(4.6, 2.1))
    y = np.arange(len(tab))
    ax.barh(y, tab.Resueltos, color=C1, height=0.55)
    for yi, v in zip(y, tab.Resueltos):
        ax.text(v + 0.2, yi, str(v), va="center", fontsize=8, color=INK)
    ax.set_yticks(y, tab.Variante)
    ax.invert_yaxis()
    ax.set_xlim(0, df.level.nunique() + 1.5)
    ax.set_xlabel(f"Niveles resueltos (de {df.level.nunique()})")
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    ax.grid(axis="y", visible=False)
    save(fig, "fig3_ablacion")


# ------------------------------------------------------------- exploracion
def exploration_figures(md: list[str]):
    df = pd.read_csv(os.path.join(RESULTS, "exploration.csv"))
    oracle = df[df.strategy == "oracle"].set_index(["level", "true_map"]).moves
    df["extra"] = df.apply(lambda r: r.moves - oracle.loc[(r.level, r.true_map)], axis=1)
    rows = []
    for lv, sub in df.groupby("level"):
        row = {"Nivel": lv, "Hipotesis": sub.hypotheses.iloc[0],
               "Mundos resolubles": (sub.strategy == "oracle").sum(),
               "Oraculo (movs)": round(sub[sub.strategy == "oracle"].moves.mean(), 1)}
        for s, lab in STRAT_LABEL.items():
            ss = sub[sub.strategy == s]
            row[lab] = f"+{ss.extra.mean():.1f} / {ss.resets.mean():.1f}"
        rows.append(row)
    md += ["## Tabla 3. Exploracion del mapeo boton-reja",
           "", "Celdas de estrategia: movimientos extra sobre el oraculo / reinicios (promedio sobre mundos).", "",
           table_md(pd.DataFrame(rows)), ""]

    levels = sorted(df.level.unique())
    x = np.arange(len(levels))
    w = 0.26
    fig, ax = plt.subplots(figsize=(4.2, 2.3))
    for k, (s, c) in enumerate(zip(STRAT_LABEL, (C1, C2, C3))):
        vals = [df[(df.level == l) & (df.strategy == s)].extra.mean() for l in levels]
        ax.bar(x + (k - 1) * w, vals, width=w - 0.03, color=c, label=STRAT_LABEL[s])
        for xi, v in zip(x + (k - 1) * w, vals):
            if v == 0:      # barra de altura cero: marcarla para que no parezca dato faltante
                ax.text(xi, 0.3, "0", ha="center", va="bottom", fontsize=6.5, color=INK2)
    ax.set_xticks(x, [str(l) for l in levels])
    ax.set_xlabel("Nivel")
    ax.set_ylabel("Movimientos extra")
    ax.legend(fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    ax.grid(axis="x", visible=False)
    save(fig, "fig4_exploracion")


# --------------------------------------------------------------------- LLM
def llm_figures(md: list[str]):
    path = os.path.join(RESULTS, "llm.csv")
    if not os.path.exists(path):
        md += ["## Tabla 4. Agentes LLM", "", "_Pendiente: correr experiments/run_llm.py con credenciales._", ""]
        return
    df = pd.read_csv(path)
    df["solved"] = df.status == "solved"
    tab = df.groupby(["agent", "model", "effort"]).agg(
        episodios=("level", "size"), resueltos=("solved", "sum"),
        long_media=("length", "mean"), turnos_medios=("turns", "mean"),
        deshacer=("undos", "sum"), acciones_invalidas=("invalid_actions", "sum"),
        costo_total_usd=("cost_usd", "sum")).round(2).reset_index()
    md += ["## Tabla 4. Agentes LLM (resumen)", "", table_md(tab), ""]

    # Comparacion por nivel con los agentes clasicos (longitud de la solucion)
    sp = os.path.join(RESULTS, "search.csv")
    if not os.path.exists(sp):
        return
    srch = pd.read_csv(sp)
    srch = srch[(srch.status == "solved") & srch.valid]
    best = srch.groupby("level").length.min()
    opt = srch[srch.algo.isin(["bfs", "astar"])].groupby("level").length.min()
    lv_llm = sorted(df.level.unique())
    llm_mean = df[df.solved].groupby(["agent", "level"]).length.mean()
    rows = []
    for l in lv_llm:
        get = lambda a: srch[(srch.algo == a) & (srch.level == l)].length  # noqa: E731
        row = {"Nivel": l, "Optimo (A*/BFS)": opt.get(l, "-"),
               "Greedy original": get("greedy_orig").iloc[0] if len(get("greedy_orig")) else "x",
               "Jerarquico": get("hierarchical").iloc[0] if len(get("hierarchical")) else "x"}
        for a, lab in (("llm_planner", "LLM planner"), ("llm_direct", "LLM directo")):
            row[lab] = round(llm_mean.get((a, l)), 1) if (a, l) in llm_mean else "x"
        rows.append(row)
    md += ["## Tabla 5. Longitud de la solucion: LLM vs. agentes clasicos", "",
           "x = no resuelto. Para el LLM: promedio de los episodios resueltos.", "",
           table_md(pd.DataFrame(rows)), ""]

    # Fig. 5: exceso sobre la mejor solucion conocida (cualquier agente, incl. LLM)
    llm_min = df[df.solved].groupby("level").length.min()
    allbest = {l: min(best.get(l, 1e9), llm_min.get(l, 1e9)) for l in lv_llm}
    fig, ax = plt.subplots(figsize=(5.2, 2.4))
    x = np.arange(len(lv_llm))
    w = 0.28
    series = [("Jerárquico", C1, [srch[(srch.algo == "hierarchical") & (srch.level == l)].length for l in lv_llm]),
              ("LLM planner + A*", C2, [pd.Series([llm_mean.get(("llm_planner", l), np.nan)]) for l in lv_llm]),
              ("LLM directo", C3, [pd.Series([llm_mean.get(("llm_direct", l), np.nan)]) for l in lv_llm])]
    for k, (lab, c, vals) in enumerate(series):
        v = [100 * (s.iloc[0] / allbest[l] - 1) if len(s) and not pd.isna(s.iloc[0]) else np.nan
             for s, l in zip(vals, lv_llm)]
        ax.bar(x + (k - 1) * w, v, width=w - 0.03, color=c, label=lab)
        for xi, vi in zip(x + (k - 1) * w, v):
            if pd.isna(vi):
                ax.text(xi, 0.5, "x", ha="center", va="bottom", fontsize=7, color=INK2)
    ax.set_xticks(x, [str(l) for l in lv_llm])
    ax.tick_params(axis="x", labelsize=7.5)
    ax.set_xlim(-0.6, len(lv_llm) - 0.4)
    ax.set_xlabel("Nivel")
    ax.set_ylabel("% sobre la mejor conocida")
    ax.legend(fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, columnspacing=1.0)
    ax.grid(axis="x", visible=False)
    save(fig, "fig5_llm_vs_clasicos")


def draw_board(ax, lv, s, scale: float = 1.0):
    """Dibuja el estado `s` del nivel recortado (dibujo propio, no arte del juego).
    `scale` multiplica tamanos de marcadores y texto (para videos)."""
    r0, r1, c0, c1 = lv.crop_bounds()
    ax.set_aspect("equal"); ax.axis("off")
    closed = lv.closed_bars(s)
    fs, kw = 7 * scale, dict(ha="center", va="center")
    for i in range(r0, r1 + 1):
        for j in range(c0, c1 + 1):
            p, x, y = (i, j), j, -i
            face = "#d9d4cc" if p in lv.solid or p in s.active_traps else "#fbfaf7"
            ax.add_patch(plt.Rectangle((x - .5, y - .5), 1, 1, fc=face, ec="#e6e2da", lw=.4 * scale))
            if p == s.player:
                ax.add_patch(plt.Circle((x, y), .33, color=INK)); continue
            if p in s.rocks:
                ax.add_patch(plt.Circle((x, y), .36, color="#a0703c"))
            elif p in s.diamonds:
                ax.plot(x, y, marker="D", ms=4.2 * scale, color=C1)
            elif p in s.holes:
                ax.add_patch(plt.Rectangle((x - .35, y - .35), .7, .7, color="#3a3a3a"))
            elif p in s.keys:
                ax.text(x, y, "k", fontsize=fs, color=C3, weight="bold", **kw)
            elif p in s.doors:
                ax.add_patch(plt.Rectangle((x - .4, y - .4), .8, .8, color=C3))
            elif p in lv.bars:
                ax.add_patch(plt.Rectangle((x - .45, y - .12), .9, .24, color=C2 if p in closed else "#f5c6a8"))
            elif p in lv.buttons:
                ax.add_patch(plt.Polygon([(x - .3, y + .25), (x + .3, y + .25), (x, y - .3)], color=C2))
            elif p == lv.goal:
                ax.text(x, y, "G", fontsize=fs, color=INK, weight="bold", **kw)
            elif p in s.active_traps:
                ax.text(x, y, "x", fontsize=fs, color=INK2, **kw)
            elif p in lv.traps:
                ax.text(x, y, "t", fontsize=fs, color=INK2, **kw)
    ax.set_xlim(c0 - .6, c1 + .6); ax.set_ylim(-r1 - .6, -r0 + .6)


def level_figure():
    """Fig. del nivel 14 dibujado con el entorno propio + observacion ASCII que recibe el LLM."""
    import sys
    sys.path.insert(0, os.path.dirname(RESULTS))
    from experiments.run_benchmark import build_levels
    lv = build_levels()[14]
    s0 = lv.start
    r0, r1, c0, c1 = lv.crop_bounds()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(3.4, 2.05), gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01, wspace=0.08)
    draw_board(ax, lv, s0)
    txt = "\n".join(l[c0:c1 + 1] for l in lv.render(s0).split("\n")[r0:r1 + 1])
    ax2.axis("off")
    ax2.text(0.02, .5, txt, family="monospace", fontsize=8.2, va="center", ha="left", color=INK, linespacing=1.05)
    save(fig, "fig0_nivel14")


def main():
    style()
    level_figure()
    md = ["# Resultados (generado por experiments/make_figures.py)", ""]
    for fn, f in [(search_figures, "search.csv"), (ablation_figures, "ablation.csv"),
                  (exploration_figures, "exploration.csv"), (llm_figures, None)]:
        if f is None or os.path.exists(os.path.join(RESULTS, f)):
            fn(md)
    with open(os.path.join(RESULTS, "tables.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print(f"-> {RESULTS}/tables.md")


if __name__ == "__main__":
    main()
