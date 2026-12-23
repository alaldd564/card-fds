"""리포트용 그래프 공통 설정."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"

plt.rcParams.update(
    {
        "font.family": ["Malgun Gothic", "AppleGothic", "NanumGothic", "WenQuanYi Zen Hei"],
        "axes.unicode_minus": False,
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "grid.color": GRID,
        "axes.titlelocation": "left",
        "axes.titlesize": 12,
        "figure.dpi": 150,
    }
)
