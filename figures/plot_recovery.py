"""Draw the three baseline comparisons directly from the derived CSV."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def plot(table: Path, folder: Path):
    with table.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    cases = {"carryover": "Active carryover", "retained_organisation": "Retained organisation",
             "environmental_reassembly": "Environmental reassembly"}
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.4), sharex=True, sharey=True)
    for ax, (case, title) in zip(axes, cases.items()):
        ax.set_title(title, fontsize=11)
        ax.axhline(.8, color="#666666", ls=":", lw=1.3)
        ax.axvline(0, color="#555555", lw=.9)
        for material, color, marker in (("fragment", "#006c66", "o"), ("rearranged", "#9e4523", "+")):
            points = [r for r in rows if r["mechanism"] == case and r["material"] == material]
            ax.plot([int(r["step"]) for r in points], [float(r["relative_activity"]) for r in points],
                    color=color, marker=marker, markevery=2, mfc="white", ms=5,
                    ls="-" if material == "fragment" else "--", lw=1.4, label=material.capitalize())
        ax.set(xlim=(-1, 25), ylim=(0, 1.05), xticks=[0, 8, 16, 24], yticks=[0, .2, .4, .6, .8, 1])
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].set_ylabel("Activity / parent activity")
    fig.supxlabel("Time since breakup (model steps)", y=.18, fontsize=10)
    handles, _ = axes[0].get_legend_handles_labels()
    handles.append(Line2D([], [], color="#666666", ls=":", label="Threshold (0.80)"))
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False)
    fig.subplots_adjust(left=.085, right=.985, bottom=.32, top=.86, wspace=.16)
    for ext in ("svg", "png"):
        fig.savefig(folder / f"recovery.{ext}", dpi=200)
    plt.close(fig)
