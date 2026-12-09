"""Light chart style shared by the report: navy for the main series, amber only for delays and problems."""
import matplotlib as mpl

NAVY = "#1B2A41"
INK = "#24303F"
MUTED = "#6B7686"
GRID = "#E6E9EE"
AMBER = "#E8A33D"
SOFT = "#B8C2D1"
TEAL = "#2A9D8F"


def apply() -> None:
    mpl.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "text.color": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "grid.color": GRID, "axes.grid": True, "axes.grid.axis": "y",
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left", "axes.titlepad": 12,
        "font.size": 10, "figure.dpi": 120, "figure.figsize": (8, 3.6),
        "axes.prop_cycle": mpl.cycler(color=[NAVY, AMBER, TEAL, SOFT]),
    })
