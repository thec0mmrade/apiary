"""A hidden chamber: press ``w`` anywhere in the hive.

A donut.c-style renderer (after Andy Sloane's spinning ASCII torus) applied
to a different solid: the clan's actual emblem, taken from the vector logo
and extruded into a thin slab, then spun about its vertical axis like the
pendant it was in '93. Surface points carry their normals; each frame the
cloud is rotated, orthographically projected into a z-buffered character
grid, and shaded with the classic luminance ramp in hive amber.
"""

from __future__ import annotations

import math

from rich.style import Style
from rich.text import Text
from textual import events
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widgets import Static

from . import palette as P

# -- geometry ----------------------------------------------------------------
#
# The silhouette below is the clan's actual emblem — rasterized from the
# vector logo (500×457, the Inkscape tracing on Wikipedia), downsampled to a
# 58×52 cell grid, and trimmed. Two flaring arms, the deep valley between the
# inner ones, and the bird rising out of its center: body in the middle, tail
# slipping past the bottom edge. '#' = filled, '.' = void.

_SILHOUETTE = (
    "......#...................................................",
    "......####................................................",
    ".....########....................................####.....",
    "....############...............................######.....",
    "....###############.........................##########....",
    "...###################....................#############...",
    "...#####################................###############...",
    "...#####################.............###################..",
    "..#####################............#####################..",
    "..#####################............#####################..",
    ".#####################.............######################.",
    ".#####################..............#####################.",
    ".#####################..............#####################.",
    ".#####################........##....#####################.",
    "#####################........####...#####################.",
    "######################.....######...######################",
    "######################....########..######################",
    "######################...#########.#######################",
    "#######################...########.#######################",
    "#########################.################################",
    "##########################################################",
    "##########################################################",
    "##########################################################",
    ".#########################################################",
    ".#########################################################",
    ".#########################################################",
    ".########################################################.",
    ".########################################################.",
    "..#######################################################.",
    "..#######################################################.",
    "..#############################..########################.",
    "...############################..#######################..",
    "...############################...######################..",
    "....###########################...#####################...",
    "....###########################...#####################...",
    ".....##########################...####################....",
    ".....##########################....###################....",
    "......#########################....##################.....",
    ".......########################....##################.....",
    "........#######################....#################......",
    ".........######################....################.......",
    "..........#####################....###############........",
    "...........####################....##############.........",
    ".............##################.....#############.........",
    "..............##################....############..........",
    "................################....##########............",
    "...................#############....#########.............",
    "......................###########...########..............",
    "...........................######...#######...............",
    "....................................#####.................",
    "....................................####..................",
    "....................................###...................",
)

_DEPTH = 3.0    # slab thickness, logo units
_TILT = 0.30    # fixed tilt toward the viewer, radians
_SPIN = 1.9     # radians per second
_FPS = 14
_LUM = ".,-~:;=!*#$@"

_LIGHT = (0.35, 0.55, 0.75)
_ln = math.sqrt(sum(c * c for c in _LIGHT))
_LHAT = tuple(c / _ln for c in _LIGHT)  # unit light direction, view space

_STYLES = (Style(color=P.MUTED), Style(color=P.AMBER), Style(color=P.CREAM, bold=True))

_TONE = {i: 0 for i in range(3)}
_TONE.update({i: 1 for i in range(3, 10)})
_TONE.update({10: 2, 11: 2})


def _rasterize() -> set[tuple[int, int]]:
    """Filled silhouette cells ``(i, j)``; ``i`` → x ∈ [i, i+1], ``j`` → logo y ∈ [j-26, j-25]."""
    cells: set[tuple[int, int]] = set()
    for j, row in enumerate(_SILHOUETTE):
        for i, ch in enumerate(row):
            if ch == "#":
                cells.add((i, j))
    return cells


def _point_cloud() -> list[tuple[float, float, float, float, float, float]]:
    """Surface points ``(x, y, z, nx, ny, nz)`` of the extruded silhouette.

    World axes: x right, y up (the logo's logo-y is negated into world y),
    z toward the viewer. Interior faces between neighboring filled cells are
    culled — they can never be seen and would only fatten the cloud.
    """
    filled = _rasterize()
    d = _DEPTH / 2
    pts: list[tuple[float, float, float, float, float, float]] = []
    for i, j in filled:
        x = i + 0.5
        y = -(j + 0.5 - 26.0)  # world y, up positive
        # front + back faces (2×2 samples each)
        for oz, sgn in ((d - 0.15, 1.0), (-d + 0.15, -1.0)):
            for ox in (-0.28, 0.28):
                for oy in (-0.28, 0.28):
                    pts.append((x + ox, y + oy, oz, 0.0, 0.0, sgn))
        # exposed vertical sides (left/right), 2×4 in (y, z) — the rim becomes
        # a large visible surface edge-on, so it needs z-depth to read as solid
        for oi, nx in ((-1, -1.0), (1, 1.0)):
            if (i + oi, j) not in filled:
                for oy in (-0.28, 0.28):
                    for oz in (-d + 0.25, -0.25, 0.25, d - 0.25):
                        pts.append((x + oi * 0.5, y + oy, oz, nx, 0.0, 0.0))
        # exposed horizontal sides (top/bottom of the glyph), 2×4 in (x, z)
        for oj, ny in ((-1, 1.0), (1, -1.0)):  # grid j-1 is higher on screen → +y
            if (i, j + oj) not in filled:
                for ox in (-0.28, 0.28):
                    for oz in (-d + 0.25, -0.25, 0.25, d - 0.25):
                        pts.append((x + ox, y + oj * 0.5, oz, 0.0, ny, 0.0))
    return pts


_CLOUD = _point_cloud()

# Boundary cells of the silhouette, as (x, y) centers. A linear functional
# (any rotation axis) attains its extremum over the solid at a silhouette
# vertex, so these ~250 points bound the projected extents of the *rotated*
# cloud exactly — and cheaply, without transforming 17k points per frame.
def _boundary_cells() -> tuple[tuple[float, float], ...]:
    filled = _rasterize()
    out = []
    for i, j in sorted(filled):
        if any((i + di, j + dj) not in filled for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            out.append((i + 0.5, -(j + 0.5 - 26.0)))
    return tuple(out)

_BOUNDARY = _boundary_cells()

_CT, _ST = math.cos(_TILT), math.sin(_TILT)


def _frame(t: float, cols: int, rows: int) -> Text:
    """Render the spinning emblem at time ``t`` (seconds) into a bounding-box Text."""
    if cols < 12 or rows < 6:
        return Text("")
    ca, sa = math.cos(t * _SPIN), math.sin(t * _SPIN)
    d = _DEPTH / 2
    # Projected extents of the rotated solid. Turning the coin feeds an
    # x·sin(spin)·sin(tilt) term into the vertical axis, so the silhouette
    # grows taller toward edge-on — the scale must be fit per frame or the
    # arms and tail get clipped against the screen edge.
    xs = [ca * x for x, _ in _BOUNDARY]
    xmax, xmin = max(xs) + abs(sa) * d, min(xs) - abs(sa) * d
    ys = [_CT * y + sa * _ST * x for x, y in _BOUNDARY]
    ymax, ymin = max(ys) + abs(ca) * _ST * d, min(ys) - abs(ca) * _ST * d
    xmid, ymid = (xmin + xmax) / 2, (ymin + ymax) / 2
    # char cells are ~1:2 (w:h), so the y axis gets half the chars-per-unit
    scale = min((cols - 2) / (xmax - xmin), 2 * (rows - 2) / (ymax - ymin))
    cells: dict[tuple[int, int], tuple[float, tuple[int, str]]] = {}  # (xi, yi) → (depth, (ramp idx, char))

    for x, y, z, nx, ny, nz in _CLOUD:
        # spin about the vertical axis, then the fixed tilt
        x1, z1 = x * ca + z * sa, -x * sa + z * ca
        y1, z2 = y * _CT - z1 * _ST, y * _ST + z1 * _CT
        nx1, nz1 = nx * ca + nz * sa, -nx * sa + nz * ca
        ny1, nz2 = ny * _CT - nz1 * _ST, ny * _ST + nz1 * _CT

        b = 0.10 + 0.90 * abs(nx1 * _LHAT[0] + ny1 * _LHAT[1] + nz2 * _LHAT[2])
        idx = min(len(_LUM) - 1, int(b * len(_LUM)))
        px = cols / 2 + (x1 - xmid) * scale
        py = rows / 2 - (y1 - ymid) * scale * 0.5
        xi, yi = round(px), round(py)
        if not (0 <= xi < cols and 0 <= yi < rows):
            continue  # safety net only — the per-frame fit should make this a no-op
        key = (xi, yi)
        old = cells.get(key)
        if old is None or z2 > old[0]:
            cells[key] = (z2, (idx, _LUM[idx]))

    # bounding box of drawn cells → compact Text, centered by the Static
    if not cells:
        return Text("")
    xs = [k[0] for k in cells]
    ys = [k[1] for k in cells]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    out = Text()
    for py in range(y0, y1 + 1):
        if py > y0:
            out.append("\n")
        for px in range(x0, x1 + 1):
            cell = cells.get((px, py))
            if cell is None:
                out.append(" ")
            else:
                idx, ch = cell[1]
                out.append(ch, _STYLES[_TONE[idx]])
    return out


class WuScreen(ModalScreen[None]):
    """Full-screen overlay rendering the spinning emblem. Any key dismisses."""

    DEFAULT_CSS = """
    WuScreen {
        background: $background;
        align: center middle;
    }
    #wu {
        width: auto;
        height: auto;
        content-align: center middle;
    }
    """

    def compose(self):
        yield Static(id="wu")

    def on_mount(self) -> None:
        self._t = 0.0
        self.set_interval(1 / _FPS, self._tick)
        self._tick()

    def _tick(self) -> None:
        try:
            static = self.query_one("#wu", Static)
        except NoMatches:
            return
        static.update(_frame(self._t, max(0, self.size.width - 2), max(0, self.size.height - 2)))
        self._t += 1 / _FPS

    def on_key(self, event: events.Key) -> None:
        event.stop()
        event.prevent_default()
        self.dismiss()
