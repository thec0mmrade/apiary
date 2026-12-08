"""The animated hive: seams as honeycomb cells, foragers as bees.

Each hypothesis family (a corpus "seam") gets a hex cell whose border heats toward
amber as probes land in it, then decays, the pheromone gradient made visible.
A fixed ``commons`` cell is where bees fly to deposit. Probes throw sparks, findings
detonate a ring burst. Purely decorative over the State: nothing here is a source of truth.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from rich.style import Style
from rich.text import Text
from textual.widget import Widget

from ..events import Event
from ..store import State
from . import palette as P

CW = 20  # cell width in columns
CH = 4  # cell height in rows
COMMONS = "◈ commons"
FPS = 15


@dataclass
class Bee:
    fid: str
    color: str
    x: float
    y: float
    tx: float = 0.0
    ty: float = 0.0
    seed: float = 0.0
    trail: deque = field(default_factory=lambda: deque(maxlen=7))
    family: str = ""


@dataclass
class Spark:
    x: float
    y: float
    glyph: str
    color: str
    ttl: int


@dataclass
class Burst:
    x: float
    y: float
    color: str
    age: int = 0
    life: int = 18


class HiveCanvas(Widget):
    DEFAULT_CSS = """
    HiveCanvas { height: 1fr; min-height: 12; }
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.families: list[str] = [COMMONS]
        self.heat: dict[str, float] = {COMMONS: 0.0}
        self.flash: dict[str, int] = {}
        self.bees: dict[str, Bee] = {}
        self.sparks: list[Spark] = []
        self.bursts: list[Burst] = []
        self.stats: dict[str, tuple[int, int]] = {}  # family -> (hypotheses, proven)
        self.frame = 0
        self.paused = False

    def on_mount(self) -> None:
        self.set_interval(1 / FPS, self._tick)

    # ------------------------------------------------------------------ layout
    def _grid(self) -> tuple[int, int]:
        w = max(CW, self.size.width)
        cols = max(1, (w - CW // 2) // CW)
        return cols, CH

    def cell_origin(self, family: str) -> tuple[int, int]:
        cols, _ = self._grid()
        i = self.families.index(family) if family in self.families else 0
        r, c = divmod(i, cols)
        x = c * CW + (CW // 2 if r % 2 else 0)
        return x, r * CH + 1

    def cell_center(self, family: str) -> tuple[float, float]:
        x, y = self.cell_origin(family)
        return x + CW / 2, y + CH / 2

    def _ensure_family(self, family: str) -> None:
        if family and family not in self.families:
            self.families.append(family)
            self.heat.setdefault(family, 0.0)

    def _bee(self, fid: str) -> Bee:
        bee = self.bees.get(fid)
        if bee is None:
            cx, cy = self.cell_center(COMMONS)
            bee = Bee(fid, P.forager_color(len(self.bees)), cx, cy, cx, cy, seed=len(self.bees) * 1.7)
            self.bees[fid] = bee
        return bee

    def color_of(self, fid: str) -> str:
        return self._bee(fid).color

    # ------------------------------------------------------------------ state
    def sync(self, state: State) -> None:
        """Full resync (after a seek or the initial load): families, stats, bee targets."""
        fams: dict[str, list[int]] = {}
        for h in state.hypotheses.values():
            fam = h.family or (state.foragers[h.forager].lead if h.forager in state.foragers else "") or "unsorted"
            self._ensure_family(fam)
            s = fams.setdefault(fam, [0, 0])
            s[0] += 1
            s[1] += h.status == "proven"
        self.stats = {k: (v[0], v[1]) for k, v in fams.items()}
        for fid, fg in state.foragers.items():
            bee = self._bee(fid)
            if not bee.family:
                latest = [h for h in state.hypotheses.values() if h.forager == fid]
                if latest:
                    bee.family = latest[-1].family or "unsorted"
            target = COMMONS if fg.phase == "cascade" or not bee.family else bee.family
            bee.tx, bee.ty = self.cell_center(target)

    def on_events(self, state: State, events: list[Event]) -> None:
        for ev in events:
            fid = ev.forager
            if ev.type == "hyp.new":
                fam = ev.get("family") or "unsorted"
                self._ensure_family(fam)
                if fid:
                    self._bee(fid).family = fam
            elif ev.type == "probe" and fid:
                bee = self._bee(fid)
                h = state.hypotheses.get(ev.get("hyp", ""))
                fam = (h.family if h and h.family else bee.family) or "unsorted"
                self._ensure_family(fam)
                bee.family = fam
                self.heat[fam] = min(1.0, self.heat.get(fam, 0.0) + 0.09)
                flag = ev.get("verdict") == "flag"
                self.sparks.append(Spark(bee.x + 1, bee.y - 1, "✦" if flag else "·",
                                         P.CORAL if flag else P.AMBER_DIM, 8 if flag else 4))
            elif ev.type == "finding":
                h = state.hypotheses.get(ev.get("hyp", ""))
                fam = h.family if h and h.family else (self._bee(fid).family if fid else COMMONS)
                self._ensure_family(fam or COMMONS)
                cx, cy = self.cell_center(fam or COMMONS)
                self.bursts.append(Burst(cx, cy, P.GREEN))
                self.bursts.append(Burst(cx, cy, P.AMBER, age=-4))
                self.flash[fam or COMMONS] = 20
                self.heat[fam or COMMONS] = 1.0
            elif ev.type == "deposit":
                self.heat[COMMONS] = min(1.0, self.heat[COMMONS] + 0.15)
                self.flash[COMMONS] = 6
            elif ev.type == "anomaly" and fid:
                bee = self._bee(fid)
                self.sparks.append(Spark(bee.x - 1, bee.y, "?", P.VIOLET, 14))
        self.sync(state)

    # ------------------------------------------------------------------ animation
    def _tick(self) -> None:
        if self.paused or not self.display:
            return
        self.frame += 1
        t = self.frame / FPS
        for bee in self.bees.values():
            # Wander around the target in a small figure-eight so idle bees still look alive.
            wx = math.sin(t * 1.9 + bee.seed) * (CW / 2 - 4)
            wy = math.sin(t * 3.1 + bee.seed * 2) * 0.7
            gx, gy = bee.tx + wx, bee.ty + wy
            nx = bee.x + (gx - bee.x) * 0.18
            ny = bee.y + (gy - bee.y) * 0.18
            if round(nx) != round(bee.x) or round(ny) != round(bee.y):
                bee.trail.append((bee.x, bee.y))
            bee.x, bee.y = nx, ny
        for fam in list(self.heat):
            self.heat[fam] *= 0.996
        self.flash = {k: v - 1 for k, v in self.flash.items() if v > 1}
        for s in self.sparks:
            s.ttl -= 1
            s.y -= 0.15
        self.sparks = [s for s in self.sparks if s.ttl > 0][-60:]
        for b in self.bursts:
            b.age += 1
        self.bursts = [b for b in self.bursts if b.age < b.life]
        self.refresh()

    # ------------------------------------------------------------------ drawing
    def render(self) -> Text:
        w, h = max(1, self.size.width), max(1, self.size.height)
        chars = [[" "] * w for _ in range(h)]
        styles: list[list[str | None]] = [[None] * w for _ in range(h)]

        def put(x: float, y: float, s: str, color: str | None) -> None:
            xi, yi = int(round(x)), int(round(y))
            for k, ch in enumerate(s):
                if 0 <= yi < h and 0 <= xi + k < w:
                    chars[yi][xi + k] = ch
                    styles[yi][xi + k] = color

        for fam in self.families:
            x, y = self.cell_origin(fam)
            if y + CH > h:
                continue
            heat = self.heat.get(fam, 0.0)
            flash = self.flash.get(fam, 0)
            border = P.mix(P.LINE, P.AMBER, 0.25 + heat * 0.75)
            if flash and flash % 4 < 2:
                border = P.GREEN if fam != COMMONS else P.AMBER
            inner = CW - 4
            label = (fam if len(fam) <= inner - 1 else fam[: inner - 2] + "…").center(inner)
            hyps, proven = self.stats.get(fam, (0, 0))
            bar_n = round(heat * 6)
            info = (f"◆{hyps}" + (f" ✓{proven}" if proven else "")) if fam != COMMONS else "deposits"
            info = (info + " " + "▮" * bar_n + "▯" * (6 - bar_n)).center(inner)[:inner]
            put(x, y, "  " + "_" * inner + "  ", border)
            put(x, y + 1, " /", border)
            put(x + 2, y + 1, label, P.CREAM if fam != COMMONS else P.AMBER)
            put(x + 2 + inner, y + 1, "\\ ", border)
            put(x, y + 2, " \\", border)
            put(x + 2, y + 2, info, P.mix(P.MUTED, P.AMBER, heat))
            put(x + 2 + inner, y + 2, "/ ", border)
            put(x, y + 3, "  " + "‾" * inner + "  ", border)

        for b in self.bursts:
            if b.age < 0:
                continue
            r = 1 + b.age * 0.55
            fade = b.age / b.life
            color = P.mix(b.color, P.INK, fade)
            for k in range(16):
                a = k * math.pi / 8
                put(b.x + math.cos(a) * r * 2, b.y + math.sin(a) * r, "*" if k % 2 else "✶", color)

        for s in self.sparks:
            put(s.x, s.y, s.glyph, s.color)

        for bee in self.bees.values():
            n = len(bee.trail)
            for i, (tx, ty) in enumerate(bee.trail):
                put(tx, ty, "·", P.mix(P.INK, bee.color, (i + 1) / (n + 1) * 0.8))
            put(bee.x, bee.y, "●", bee.color)
            put(bee.x + 1, bee.y, bee.fid, P.mix(bee.color, P.CREAM, 0.3))

        text = Text(no_wrap=True, overflow="crop")
        for yi in range(h):
            row, srow = chars[yi], styles[yi]
            run_start, run_style = 0, srow[0]
            for xi in range(1, w + 1):
                if xi == w or srow[xi] != run_style:
                    text.append("".join(row[run_start:xi]), Style(color=run_style) if run_style else None)
                    if xi < w:
                        run_start, run_style = xi, srow[xi]
            if yi < h - 1:
                text.append("\n")
        return text
