"""Small display widgets and text helpers."""

from __future__ import annotations

from collections import deque

from rich.style import Style
from rich.text import Text
from textual.events import MouseDown, MouseMove, MouseUp, Resize, Show
from textual.widgets import DataTable, RichLog, Static

from ..events import PHASES
from ..model import IMPACT_BARS, IMPACT_NAMES
from ..store import PACING_LIMIT, State
from . import palette as P

SPARK = "▁▂▃▄▅▆▇█"


def bar_text(frac: float, width: int = 12, color: str = P.AMBER) -> Text:
    frac = max(0.0, min(1.0, frac))
    full = int(frac * width)
    t = Text("█" * full, style=color)
    t.append("░" * (width - full), style=P.LINE)
    return t


def spark_text(values: list[float], color: str = P.AMBER) -> Text:
    top = max(values) if values and max(values) > 0 else 1.0
    return Text("".join(SPARK[min(7, int(v / top * 7.999))] if v else " " for v in values), style=color)


def status_text(status: str) -> Text:
    return Text(status, style=P.STATUS_STYLES.get(status, P.CREAM))


class PhaseChips(Static):
    """Ideation → Evaluation → Weaponization ↔ Cascade, with the active phase glowing."""

    DEFAULT_CSS = "PhaseChips { height: 3; }"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.phase = "ideation"
        self.per_forager: dict[str, list[str]] = {}
        self._pulse = 0

    def on_mount(self) -> None:
        self.set_interval(0.35, self._beat)

    def _beat(self) -> None:
        self._pulse = (self._pulse + 1) % 6
        self.refresh()

    def set_state(self, state: State) -> None:
        self.phase = state.phase
        groups: dict[str, list[str]] = {}
        for fid, fg in state.foragers.items():
            groups.setdefault(fg.phase, []).append(fid)
        self.per_forager = groups
        self.refresh()

    def render(self) -> Text:
        width = max(40, self.size.width)
        n = len(PHASES)
        sep = [" → ", " → ", " ↔ "]
        chip_w = max(12, (width - sum(len(s) for s in sep)) // n)
        glow = P.mix(P.AMBER, "#FFE08A", abs(3 - self._pulse) / 3)
        lines = [Text(), Text(), Text()]
        for i, ph in enumerate(PHASES):
            on = ph == self.phase
            label = ph.capitalize().center(chip_w - 2)
            who = " ".join(self.per_forager.get(ph, []))
            who = (who if len(who) <= chip_w - 2 else who[: chip_w - 3] + "…").center(chip_w - 2)
            if on:
                edge = Style(color=glow)
                body = Style(color=P.INK, bgcolor=glow, bold=True)
                sub = Style(color=P.INK, bgcolor=glow)
            else:
                edge = Style(color=P.LINE)
                body = Style(color=P.MUTED)
                sub = Style(color=P.MUTED, dim=True)
            lines[0].append("▗" + "▄" * (chip_w - 2) + "▖", edge)
            lines[1].append("▐", edge)
            lines[1].append(label, body)
            lines[1].append("▌", edge)
            lines[2].append("▝", edge)
            lines[2].append(who, sub if who.strip() else Style(color=P.LINE, bgcolor=glow if on else None))
            lines[2].append("▘", edge)
            if i < n - 1:
                for k, ln in enumerate(lines):
                    ln.append(sep[i] if k == 1 else " " * len(sep[i]), P.AMBER_DIM)
        out = Text()
        for k, ln in enumerate(lines):
            out.append_text(ln)
            if k < 2:
                out.append("\n")
        return out


class StatsBar(Static):
    DEFAULT_CSS = "StatsBar { height: 2; padding: 0 1; }"

    def set_state(self, state: State) -> None:
        sc = state.status_counts()
        rate = state.rate()
        viol = state.pacing_violations()
        t = Text()

        def stat(label: str, value, color: str = P.CREAM) -> None:
            t.append(f"{value}", Style(color=color, bold=True))
            t.append(f" {label}   ", P.MUTED)

        stat("hypotheses", len(state.hypotheses))
        stat("flagged", sc.get("flagged", 0) + sc.get("classified", 0), "#F2C14E")
        stat("proven", sc.get("proven", 0), P.GREEN)
        stat("parked/failed", sc.get("parked", 0) + sc.get("failed", 0), P.CORAL)
        stat("anomalies", len(state.anomalies), P.VIOLET)
        stat("findings", len(state.findings), P.GREEN)
        stat("deposits", len(state.deposits), P.AMBER)
        t.append("\n")
        t.append("budget ", P.MUTED)
        frac = state.budget_used / state.budget_max if state.budget_max else 0.0
        t.append_text(bar_text(frac, 24))
        t.append(f" {state.budget_used}/{state.budget_max or '?'}   ", P.CREAM)
        t.append("probes ", P.MUTED)
        t.append(f"{len(state.probes)}   ", P.CREAM)
        t.append("rate ", P.MUTED)
        t.append_text(spark_text(state.rate_series(None, 20)))
        t.append(f" {rate:.2f}/s", P.CORAL if viol else P.CREAM)
        if viol:
            t.append(f"   ⚠ over {PACING_LIMIT:g} req/s: {', '.join(viol)}", Style(color=P.CORAL, bold=True))
        self.update(t)


class ImpactGrid(Static):
    """One tile per impact class (I1–I5 + novelty) with the finding count."""

    DEFAULT_CSS = "ImpactGrid { height: 7; }"

    def set_state(self, state: State) -> None:
        counts = {b: 0 for b in IMPACT_BARS}
        for f in state.findings.values():
            counts[f.bar if f.bar in counts else "novelty"] += 1
        tile_w = max(14, (self.size.width or 96) // len(IMPACT_BARS) - 1)
        rows = [Text() for _ in range(5)]
        for b in IMPACT_BARS:
            n = counts[b]
            hot = n > 0
            bg = P.mix(P.PANEL, P.AMBER if b != "novelty" else P.TEAL, min(1.0, 0.35 + 0.25 * n)) if hot else P.PANEL
            fg = P.INK if hot else P.MUTED
            body = Style(color=fg, bgcolor=bg)
            lines = ["", b, str(n) if hot else "·", IMPACT_NAMES[b][: tile_w - 2], ""]
            for k, ln in enumerate(lines):
                rows[k].append(ln.center(tile_w), body + Style(bold=k in (1, 2)))
                rows[k].append(" ")
        out = Text()
        for k, r in enumerate(rows):
            out.append_text(r)
            if k < 4:
                out.append("\n")
        self.update(out)


class JournalLog(RichLog):
    """A RichLog that re-wraps its lines when it is resized.

    Stock RichLog renders each line once, at the width known at write time, and
    keeps the rendered strips: resizing the log (window, or a dragged pane
    divider) never re-wraps. This subclass keeps the source renderables and
    re-renders them at the new width. ``min_width`` defaults to 1 so lines wrap
    at the actual pane width instead of RichLog's 78-column default.
    """

    DEFAULT_CSS = "JournalLog { height: 1fr; }"

    def __init__(self, *args, min_width: int = 1, **kwargs):
        super().__init__(*args, min_width=min_width, **kwargs)
        self._sources: deque = deque(maxlen=self.max_lines)  # the original renderables
        self._last_width = 0
        self._rewrap_pending = False
        self._needs_rewrap = False
        self._rewrap_retries = 0

    def write(self, content, *args, **kwargs) -> "JournalLog":
        # Writes made before the size is known are deferred (and re-written by
        # on_resize): only record content that was actually rendered.
        before = len(self._deferred_renders)
        super().write(content, *args, **kwargs)
        if len(self._deferred_renders) == before:
            self._sources.append(content)
            # A write rendered at zero width (hidden tab, mid-layout) produces
            # one-character strips — flag for repair at the next opportunity.
            if self._size_known and not self.scrollable_content_region.width:
                self._needs_rewrap = True
        return self

    def clear(self, *args, **kwargs) -> "JournalLog":
        self._sources.clear()
        self._needs_rewrap = False
        return super().clear(*args, **kwargs)

    def on_show(self, event: Show) -> None:
        # Re-emerging from a hidden tab can leave lines wrapped at a stale width
        # (writes while hidden render at width 0), and the resize event that
        # follows may report the same width as before the hide — so re-wrap here.
        self._needs_rewrap = True
        self._schedule_rewrap()

    def on_resize(self, event: Resize) -> None:
        super().on_resize(event)  # flushes deferred writes on the first size
        if event.size.width and (event.size.width != self._last_width or self._needs_rewrap):
            self._last_width = event.size.width
            self._schedule_rewrap()

    def _schedule_rewrap(self) -> None:
        if self._rewrap_pending or not self._sources:
            return
        self._rewrap_pending = True
        self.set_timer(0.08, self._rewrap)

    def _rewrap(self) -> None:
        self._rewrap_pending = False
        if not self.scrollable_content_region.width:
            # Hidden or not yet laid out: rendering here would wrap at width 1.
            # Retry briefly — _needs_rewrap keeps the request alive for the next
            # Show/Resize even after the retries run out.
            self._rewrap_retries += 1
            if self._rewrap_retries <= 25 and self._needs_rewrap and self._sources:
                self.set_timer(0.08, self._rewrap)
            return
        self._rewrap_retries = 0
        sources = list(self._sources)
        super().clear()
        for renderable in sources:
            super().write(renderable)
        self._needs_rewrap = False


class PaneSplit(Static):
    """A one-cell draggable divider between two panes of a Horizontal row.

    Drag sideways to resize the pane named by ``target`` (the pane to the
    right of the divider): left widens it, right narrows it. Each instance
    also responds to keyboard resizing via ``HiveApp.action_journal`` for the
    journal pane.
    """

    DEFAULT_CSS = """
    PaneSplit { width: 1; height: 1fr; background: $panel; }
    PaneSplit:hover, PaneSplit.dragging { background: $primary; }
    """

    def __init__(self, target: str = "#side", min_width: int = 24, reserved: int = 46, **kwargs):
        super().__init__(**kwargs)
        self._target = target
        self._min_width = min_width
        self._reserved = reserved
        self._start_x = 0
        self._start_w = 0

    def _clamp(self, width: int) -> int:
        limit = max(self._min_width, self.app.size.width - self._reserved)
        return max(self._min_width, min(width, limit))

    def _side(self):
        return self.app.query_one(self._target)

    def on_mouse_down(self, event: MouseDown) -> None:
        self.capture_mouse(True)
        self.add_class("dragging")
        self._start_x = event.screen_x
        self._start_w = self._side().region.width  # outer width, the unit styles.width is set in

    def on_mouse_move(self, event: MouseMove) -> None:
        if event.button != 1:
            return
        self._side().styles.width = self._clamp(self._start_w - (event.screen_x - self._start_x))

    def on_mouse_up(self, event: MouseUp) -> None:
        self.remove_class("dragging")
        self.release_mouse()


class HypTable(DataTable):
    """The hypothesis ledger. The free-text column re-fits to the remaining
    width on every resize (and on refreshes), so the table never overflows
    sideways — the full text lives in the detail pane next to it."""

    COLUMNS = (("id", "id", 9), ("forager", "fg", 4), ("status", "status", 11), ("bar", "bar", 3),
               ("family", "family", 22), ("ev", "ev", 3), ("text", "hypothesis", 40))
    MIN_TEXT_WIDTH = 16

    def __init__(self, **kwargs):
        super().__init__(cursor_type="row", zebra_stripes=True, **kwargs)
        self._text_key = None

    def on_mount(self) -> None:
        for key, label, width in self.COLUMNS:
            col_key = self.add_column(label, key=key, width=width)
            if key == "text":
                self._text_key = col_key

    def on_resize(self, event: Resize) -> None:
        self._fit_text_column()

    def _fit_text_column(self) -> None:
        """Give the hypothesis column everything the fixed columns leave over."""
        avail = self.scrollable_content_region.width
        if not avail or self._text_key is None:
            return
        fixed = sum((c.width or 0) for k, c in self.columns.items() if k != self._text_key)
        text_w = max(self.MIN_TEXT_WIDTH, avail - fixed - 2 * len(self.columns) - 1)
        col = self.columns[self._text_key]
        if col.width != text_w:
            col.width = text_w
            if self.rows:
                self._update_dimensions(self.rows.keys())
            self.refresh()


class YieldChart(Static):
    """Horizontal bar chart of yield crossings per fragment family.

    Hand-rolled instead of PlotextPlot because tick labels are single-line in
    plotext; here the family names wrap to as many lines as they need and the
    bars stay aligned in a fixed column to the right.
    """

    DEFAULT_CSS = "YieldChart { height: 1fr; min-height: 10; padding: 0 1; }"

    MIN_BAR_AREA = 12

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._title = ""
        self._rows: list[tuple[str, int]] = []

    def set_data(self, title: str, rows: list[tuple[str, int]]) -> None:
        self._title = title
        self._rows = rows
        self.refresh()

    def render(self) -> Text:
        import textwrap

        width = max(40, self.size.width or 40)
        out = Text()
        if self._title:
            out.append(self._title.center(width - 2) + "\n", P.MUTED)
        if not self._rows:
            out.append("no yield rows for this target", P.MUTED)
            return out

        bar_area = max(self.MIN_BAR_AREA, width // 4)
        label_w = max(16, width - bar_area - 8)  # bar + count + gutter
        max_cross = max((c for _, c in self._rows), default=1) or 1
        packed = sum(max(1, -(-len(f) // label_w)) + 1 for f, _ in self._rows) > self.size.height - 2

        for i, (family, crossings) in enumerate(reversed(self._rows)):  # highest yield at the top, like plotext
            lines = textwrap.wrap(family, label_w) or [""]
            for line in lines[:-1]:
                out.append(line + "\n", P.CREAM)
            bar = "█" * max(1 if crossings else 0, int(crossings / max_cross * bar_area))
            out.append(lines[-1].ljust(label_w), P.CREAM)
            out.append("│", P.LINE)
            out.append(bar, P.AMBER)
            out.append(f" {crossings}\n", P.GREEN)
            if not packed and i < len(self._rows) - 1:
                out.append("\n")
        return out
