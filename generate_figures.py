from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager as fm
import matplotlib.pyplot as plt
import numpy as np

import sys
sys.path.append("/tmp/modeling-the-divide")
from model import DEM, IND, REP, Params, simulate

FIG = Path("/tmp/modeling-the-divide/figures")
FIG.mkdir(exist_ok=True)

# Register Lato font
FONT_DIR = Path.home() / ".claude" / "skills" / "charting" / "fonts"
for f in ("Lato-Regular", "Lato-Bold", "Lato-Italic"):
    p = FONT_DIR / f"{f}.ttf"
    if p.exists():
        fm.fontManager.addfont(str(p))

# OWID tokens & styling
OWID_BLUE = "#4C6A9C"   # Democrat
OWID_RED = "#E56E5A"    # Republican
OWID_PURPLE = "#A2559C" # Independent
GRID = "#eeeeee"
INK = "#1a1a1a"
MUTED = "#5b5b5b"
SRC = "#777777"

PARTY_COLOR = {DEM: OWID_BLUE, IND: OWID_PURPLE, REP: OWID_RED}
PARTY_LABEL = {DEM: "Democrat", IND: "Independent", REP: "Republican"}

plt.rcParams.update({
    "font.family": "Lato",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "text.color": INK,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "figure.dpi": 150,
})


def owid_axes(ax, ylabel=None):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(length=0)
    if ylabel:
        ax.set_ylabel(ylabel, color=MUTED)


def owid_titles(fig, ax, title, subtitle=None, x=0.0):
    ax.set_title(title, loc="left", pad=28 if subtitle else 10, color=INK)
    if subtitle:
        ax.text(x, 1.02, subtitle, transform=ax.transAxes, fontsize=11,
                color=MUTED, ha="left", va="bottom")


def _kde(data, grid, bw):
    u = (grid[:, None] - data[None, :]) / bw
    return np.exp(-0.5 * u * u).sum(axis=1) / (len(data) * bw * np.sqrt(2 * np.pi))


def fig_initial_distribution():
    r = simulate(Params(n_agents=5000, n_steps=1, seed=42))
    grid = np.linspace(0, 1, 400)
    N = len(r.parties)
    
    fig, ax = plt.subplots(figsize=(8, 4.4))
    owid_axes(ax)
    owid_titles(fig, ax, "Initial opinion distribution across parties",
                "Kernel density estimate of starting opinions (t = 0), N = 5,000 agents")

    for party in [DEM, IND, REP]:
        d = r.opinions_history[0][r.parties == party]
        iqr = np.subtract(*np.percentile(d, [75, 25]))
        bw = 0.9 * min(d.std(), iqr / 1.34) * len(d) ** (-0.2)
        dens = _kde(d, grid, bw) * (len(d) / N)
        ax.fill_between(grid, dens, color=PARTY_COLOR[party], alpha=0.35, zorder=2)
        ax.plot(grid, dens, color=PARTY_COLOR[party], lw=2.4, label=PARTY_LABEL[party], zorder=3)
    
    ax.set_xlim(0, 1)
    ax.set_ylim(bottom=0)
    ax.set_yticks([])
    ax.set_xlabel("Political opinion (0 = Left, 1 = Right)")
    
    # Direct end-of-distribution labels
    ax.text(0.24, 0.95, "Democrats", color=OWID_BLUE, fontweight="bold", fontsize=10.5)
    ax.text(0.46, 0.72, "Independents", color=OWID_PURPLE, fontweight="bold", fontsize=10.5)
    ax.text(0.68, 0.95, "Republicans", color=OWID_RED, fontweight="bold", fontsize=10.5)
    
    fig.text(0.08, -0.04, "Source: ABM initialization based on Goyal (2024), St Andrews dissertation.",
             fontsize=8.5, color=SRC)
    fig.savefig(FIG / "initial_distribution.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  initial_distribution.png done")


def fig_evolution_panel():
    p = Params(n_agents=600, exposure=0.1, n_steps=600, seed=1)
    r = simulate(p)
    steps = [0, 150, 600]
    subtitles = ["Start (t = 0)", "Forming camps (t = 150)", "Bimodal split (t = 600)"]
    bins = np.linspace(0, 1, 35)

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
    
    fig.suptitle("Simulating opinion evolution over time", fontsize=15, fontweight="bold",
                 color=INK, x=0.08, ha="left", y=1.02)
    fig.text(0.08, 0.94, "Opinion distributions by party under baseline exposure (E = 0.10, N = 600)",
             fontsize=11, color=MUTED, ha="left")

    for i, (ax, t, subt) in enumerate(zip(axes, steps, subtitles)):
        owid_axes(ax)
        sigma = r.opinions_history[t].std()
        ax.set_title(f"{subt}\nPolarization σ = {sigma:.2f}", fontsize=11, color=INK,
                     fontweight="bold", loc="left", pad=10)
        
        for party in [DEM, IND, REP]:
            mask = r.parties == party
            ax.hist(r.opinions_history[t][mask], bins=bins, color=PARTY_COLOR[party],
                    alpha=0.6, label=PARTY_LABEL[party] if (i == 0 and t == 0) else None, zorder=2)
            
        ax.set_xlim(0, 1)
        ax.set_xlabel("Opinion (0 = Left, 1 = Right)")

    axes[0].set_ylabel("Number of agents", color=MUTED)
    axes[0].legend(frameon=False, loc="upper right", fontsize=9)
    
    fig.text(0.08, -0.05, "Source: Agent-based simulation run, Goyal (2024). Baseline parameters.",
             fontsize=8.5, color=SRC)
    fig.savefig(FIG / "evolution_panel.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  evolution_panel.png done")


def fig_independents_dampen(seeds=range(10)):
    shares = [0.0, 0.1, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7]
    means, sds = [], []
    for ind in shares:
        finals = []
        for s in seeds:
            dem = rep = (1.0 - ind) / 2.0
            p = Params(n_agents=500, dem_proportion=dem, ind_proportion=ind,
                       rep_proportion=rep, exposure=0.1, tolerance=0.1,
                       gini=0.434, n_steps=500, seed=s)
            finals.append(simulate(p).polarization[-1])
        means.append(np.mean(finals))
        sds.append(np.std(finals))
    means, sds = np.array(means), np.array(sds)

    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    owid_axes(ax, ylabel="Final polarization (σ of opinions)")
    owid_titles(fig, ax, "Independents dampen polarization once above ~25%",
                "Mean final opinion standard deviation across 10 random seeds (t = 500)")

    ax.fill_between(shares, means - sds, means + sds, color=OWID_BLUE, alpha=0.15, zorder=2)
    ax.plot(shares, means, "o-", color=OWID_BLUE, lw=2.6, ms=6, zorder=3)
    
    # Reference line for US proportion (~34%)
    ax.axvline(0.34, color="#888", ls="--", lw=1.2, zorder=2)
    ax.text(0.35, 0.44, "US share (~34%)", fontsize=9.5, color=MUTED)

    # Annotate turning point hump
    ax.annotate("Peak polarization (~25%)\nSmall center bloc repels partisans",
                xy=(0.25, means[3]), xytext=(0.04, 0.43),
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=1),
                fontsize=9, color=MUTED)

    ax.set_xlabel("Independent share of population (%)")
    ax.set_xlim(-0.02, 0.72)
    ax.set_ylim(0.20, 0.48)
    
    # Format x-axis as percentage
    ax.set_xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    ax.set_xticklabels(["0%", "10%", "20%", "30%", "40%", "50%", "60%", "70%"])

    fig.text(0.08, -0.05, "Source: Agent-based simulation sweep across 10 random seeds. Shaded band is ±1 SD.",
             fontsize=8.5, color=SRC)
    fig.savefig(FIG / "independents_dampen.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  independents_dampen.png done")


def sweep(param_name, values, base=None, n_steps=400, seeds=(0, 1, 2, 3, 4)):
    base = base or {}
    out = []
    for v in values:
        finals = []
        for s in seeds:
            kwargs = dict(n_agents=500, n_steps=n_steps, seed=s, **base)
            kwargs[param_name] = v
            r = simulate(Params(**kwargs))
            finals.append(r.polarization[-1])
        out.append(np.mean(finals))
    return np.array(out)


def fig_sensitivity_exposure():
    vals = [0.05, 0.1, 0.2, 0.4, 0.8]
    sig = sweep("exposure", vals)
    
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    owid_axes(ax, ylabel="Final polarization (σ of opinions)")
    owid_titles(fig, ax, "Cross-cutting exposure accelerates polarization",
                "Mean final opinion dispersion across 5 seeds by reach parameter E")

    ax.plot(vals, sig, "o-", color=OWID_BLUE, lw=2.6, ms=6, zorder=3)
    ax.set_xlabel("Exposure parameter (E)")
    ax.set_ylim(0.0, 0.55)
    ax.set_xlim(0.0, 0.85)

    fig.text(0.08, -0.05, "Source: Parameter sweep (N = 500 agents, t = 400 steps). Mean over 5 runs.",
             fontsize=8.5, color=SRC)
    fig.savefig(FIG / "sensitivity_exposure.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  sensitivity_exposure.png done")


def fig_sensitivity_gini():
    vals = [0.25, 0.35, 0.434, 0.55, 0.7]
    sig = sweep("gini", vals)
    
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    owid_axes(ax, ylabel="Final polarization (σ of opinions)")
    owid_titles(fig, ax, "Higher economic inequality deepens political divide",
                "Mean final opinion dispersion across 5 seeds by Gini coefficient")

    ax.plot(vals, sig, "o-", color=OWID_BLUE, lw=2.6, ms=6, zorder=3)
    
    # US baseline Gini reference
    ax.axvline(0.434, color="#888", ls="--", lw=1.2, zorder=2)
    ax.text(0.445, 0.15, "US baseline\n(Gini = 0.434)", fontsize=9.5, color=MUTED)

    ax.set_xlabel("Gini coefficient")
    ax.set_ylim(0.0, 0.55)
    ax.set_xlim(0.20, 0.75)

    fig.text(0.08, -0.05, "Source: Parameter sweep (tolerance re-scaled by Gini). Mean over 5 runs.",
             fontsize=8.5, color=SRC)
    fig.savefig(FIG / "sensitivity_gini.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  sensitivity_gini.png done")


if __name__ == "__main__":
    fig_initial_distribution()
    fig_evolution_panel()
    fig_independents_dampen()
    fig_sensitivity_exposure()
    fig_sensitivity_gini()
