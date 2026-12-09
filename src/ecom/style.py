"""Shared chart style: dark background, one accent colour, red only for problems."""
import matplotlib as mpl

BG = "#0D1218"
CARD = "#161D26"
TEXT = "#E7ECF1"
MUTED = "#98A4B3"
GRID = "#26303D"
ACCENT = "#4FB3D9"
BAD = "#FF6B6B"
GOOD = "#3DDC84"
NEUTRAL = "#5B6878"


def apply() -> None:
    mpl.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "text.color": TEXT,
        "xtick.color": MUTED, "ytick.color": MUTED, "grid.color": GRID,
        "axes.grid": True, "grid.linestyle": ":", "axes.spines.top": False,
        "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 13,
        "axes.titlelocation": "left", "font.size": 10, "figure.dpi": 110,
        "axes.prop_cycle": mpl.cycler(color=[ACCENT, BAD, GOOD, MUTED]),
    })
