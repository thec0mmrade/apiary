"""HiveApp: the Textual application."""

from __future__ import annotations

import time
from datetime import date
from pathlib import Path

from rich.style import Style
from rich.text import Text
from textual import on
from textual.app import App, ComposeResult, SystemCommand
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.theme import Theme
from textual.widgets import (DataTable, Footer, Input, Label, ProgressBar, RichLog, Static, TabbedContent,
                             TabPane, Tree)

from ..events import Event
from ..model import HYP_STATUSES, IMPACT_NAMES
from ..parsers.commons import CommonsTarget, load_commons
from ..sources import LiveSource, ReplaySource
from ..store import State, fold
from . import palette as P
from .hive_canvas import HiveCanvas
from .widgets import (HypTable, ImpactGrid, JournalLog, PaneSplit, PhaseChips, StatsBar, YieldChart,
                      bar_text, spark_text, status_text)
from .wu import WuScreen

APIARY_THEME = Theme(
    name="apiary",
    primary=P.AMBER,
    secondary=P.TEAL,
    accent=P.AMBER,
    foreground=P.CREAM,
    background=P.INK,
    surface=P.INK2,
    panel=P.PANEL,
    success=P.GREEN,
    warning="#F2C14E",
    error=P.CORAL,
    dark=True,
)

TABS = ("hive", "foragers", "hyps", "findings", "commons")
LOG_REPLAY_TAIL = 300


class HiveApp(App):
    CSS_PATH = "hive.tcss"
    TITLE = "apiary · hive"

    BINDINGS = [
        Binding("1", "tab('hive')", "Hive"),
        Binding("2", "tab('foragers')", "Foragers"),
        Binding("3", "tab('hyps')", "Hypotheses"),
        Binding("4", "tab('findings')", "Findings"),
        Binding("5", "tab('commons')", "Commons"),
        Binding("space", "toggle_pause", "Pause"),
        Binding("plus,equals_sign,equal", "speed(2)", "Faster", show=False),
        Binding("minus", "speed(0.5)", "Slower", show=False),
        Binding("left_square_bracket", "scrub(-25)", "Back", show=False),
        Binding("right_square_bracket", "scrub(25)", "Fwd", show=False),
        Binding("home", "seek(0)", "Start", show=False),
        Binding("end", "seek(-1)", "End", show=False),
        Binding("less_than_sign,<", "journal(-4)", "Journal narrower", show=False),
        Binding("greater_than_sign,>", "journal(4)", "Journal wider", show=False),
        Binding("f", "cycle_filter", "Filter", show=False),
        Binding("slash", "focus_search", "Search", show=False),
        Binding("escape", "blur", "Unfocus", show=False),
        Binding("r", "reload_commons", "Reload commons", show=False),
        Binding("w", "wu", show=False),  # hidden chamber — undocumented on purpose
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, *, replay: ReplaySource | None = None, live: LiveSource | None = None,
                 commons: Path | None = None, label: str = ""):
        super().__init__()
        self.replay = replay
        self.live = live
        self.commons_root = commons
        self.label = label
        self.state = State()
        self.live_paused = False
        self._held: list[Event] = []
        self._dirty = True
        self._log_seen = 0
        self._last_tick = time.monotonic()
        self._hfilter_status: str | None = None
        self._hfilter_text = ""
        self._commons: list[CommonsTarget] = []
        self._plot_target: CommonsTarget | None = None
        self._tick_n = 0

    # ------------------------------------------------------------------ compose
    def compose(self) -> ComposeResult:
        yield Static(id="topbar")
        with Horizontal(id="replaybar", classes="" if self.replay else "hidden"):
            yield ProgressBar(id="replayprog", total=100, show_eta=False)
        with TabbedContent(initial="hive"):
            with TabPane("Hive ¹", id="hive"):
                with Horizontal():
                    with Vertical(id="hive-main"):
                        yield PhaseChips()
                        yield HiveCanvas(id="canvas")
                        yield StatsBar()
                    yield PaneSplit(id="journal-split")
                    with Vertical(id="side"):
                        yield Label("RESEARCH JOURNAL", classes="pane-title")
                        yield JournalLog(id="log", wrap=True, max_lines=2000, markup=False)
            with TabPane("Foragers ²", id="foragers"):
                yield DataTable(id="ftable", cursor_type="row", zebra_stripes=True)
                yield Static(id="fdetail")
            with TabPane("Hypotheses ³", id="hyps"):
                with Horizontal(id="hbar"):
                    yield Input(placeholder="/ search id, family, text …", id="hfilter")
                    yield Static(id="hstatus")
                with Horizontal():
                    yield HypTable(id="htable")
                    yield PaneSplit(target="#hdetail", min_width=28, reserved=90, id="hyps-split")
                    yield Static(id="hdetail")
            with TabPane("Findings ⁴", id="findings"):
                yield ImpactGrid(id="impact")
                yield DataTable(id="findtable", cursor_type="row", zebra_stripes=True)
                yield Static(id="finddetail")
            with TabPane("Commons ⁵", id="commons"):
                with Horizontal():
                    yield Tree("commons", id="ctree")
                    with Vertical(id="cright"):
                        yield YieldChart(id="cplot")
                        yield Static(id="cdetail")
        yield Footer()

    def on_mount(self) -> None:
        self.register_theme(APIARY_THEME)
        self.theme = "apiary"
        ft = self.query_one("#ftable", DataTable)
        for key, label in (("id", "forager"), ("lead", "lease"), ("status", "status"), ("phase", "phase"),
                           ("budget", "budget"), ("used", "used"), ("rate", "req/s"), ("spark", "activity (60s)")):
            ft.add_column(label, key=key)
        fdt = self.query_one("#findtable", DataTable)
        for key, label in (("id", "finding"), ("bar", "bar"), ("class", "class"), ("forager", "fg"),
                           ("hyp", "hypothesis"), ("status", "status")):
            fdt.add_column(label, key=key)
        self._load_commons()
        self._update_hstatus()

        if self.live is not None:
            initial = self.live.initial()
            self.ingest(initial)
            self.run_worker(self.live.run(self.ingest), exclusive=True, group="live")
        self.set_interval(1 / 30, self._tick)
        self.set_interval(0.12, self._flush)

    # ------------------------------------------------------------------ data in
    def ingest(self, events: list[Event]) -> None:
        if not events:
            return
        if self.live is not None and self.live_paused:
            self._held.extend(events)
            return
        self.state.apply_all(events)
        self.query_one(HiveCanvas).on_events(self.state, events)
        self._dirty = True

    def _tick(self) -> None:
        now = time.monotonic()
        dt, self._last_tick = now - self._last_tick, now
        self._tick_n += 1
        if self.replay is not None:
            self.ingest(self.replay.advance(dt))
        if self._tick_n % 15 == 0:
            self._refresh_topbar()

    def _reset_to(self, prefix: list[Event]) -> None:
        self.state = fold(prefix)
        canvas = self.query_one(HiveCanvas)
        canvas.bees.clear()
        canvas.sparks.clear()
        canvas.bursts.clear()
        canvas.sync(self.state)
        log = self.query_one("#log", RichLog)
        log.clear()
        for line in list(self.state.log)[-LOG_REPLAY_TAIL:]:
            log.write(self._log_text(line))
        self._log_seen = self.state.log_seq
        for tid in ("#ftable", "#htable", "#findtable"):
            self.query_one(tid, DataTable).clear()
        self._dirty = True

    # ------------------------------------------------------------------ rendering
    def _flush(self) -> None:
        if not self._dirty:
            return
        try:
            self._flush_locked()
        except NoMatches:
            pass  # the flush timer can fire while the app is being torn down

    def _flush_locked(self) -> None:
        self._dirty = False
        st = self.state
        self.query_one(PhaseChips).set_state(st)
        self.query_one(StatsBar).set_state(st)
        self._refresh_log()
        self._refresh_topbar()
        self._refresh_foragers()
        self._refresh_hyps()
        self._refresh_findings()

    def _log_text(self, line) -> Text:
        t = Text()
        t.append(line.ts.strftime("%H:%M:%S "), P.AMBER_DIM)
        if line.forager:
            color = self.query_one(HiveCanvas).color_of(line.forager)
            t.append(f"{line.forager:<5}", Style(color=color, bold=True))
        else:
            t.append("hive  ", P.MUTED)
        t.append(line.text, P.LOG_STYLES.get(line.kind, P.CREAM))
        return t

    def _refresh_log(self) -> None:
        st = self.state
        new = st.log_seq - self._log_seen
        if new <= 0:
            return
        log = self.query_one("#log", RichLog)
        for line in list(st.log)[-min(new, len(st.log)):]:
            log.write(self._log_text(line))
        self._log_seen = st.log_seq

    def _refresh_topbar(self) -> None:
        st = self.state
        t = Text()
        t.append(" apiary", Style(color=P.CREAM, bold=True))
        t.append(".", Style(color=P.AMBER, bold=True))
        t.append(" hive  ", P.MUTED)
        if self.replay is not None:
            if self.replay.paused:
                t.append("⏸ PAUSED ", Style(color=P.INK, bgcolor="#F2C14E", bold=True))
            elif self.replay.done:
                t.append("■ REPLAY DONE ", Style(color=P.INK, bgcolor=P.MUTED, bold=True))
            else:
                t.append(f"▶ REPLAY ×{self.replay.speed:g} ", Style(color=P.INK, bgcolor=P.AMBER, bold=True))
            prog = self.query_one("#replayprog", ProgressBar)
            prog.update(total=max(1, len(self.replay.events)), progress=self.replay.index)
        elif self.live_paused:
            t.append(f"⏸ HOLDING {len(self._held)} ", Style(color=P.INK, bgcolor="#F2C14E", bold=True))
        else:
            beat = (self._tick_n // 15) % 2
            t.append("● LIVE ", Style(color=P.INK, bgcolor=P.GREEN if beat else P.TEAL, bold=True))
        t.append("  ")
        if st.objective:
            t.append(st.objective[:70], P.CREAM)
        if st.hunt:
            t.append(f"  [{st.hunt} hunt]", P.AMBER)
        if st.target:
            t.append(f"  @ {st.target}", P.MUTED)
        if self.label:
            t.append(f"  · {self.label}", P.MUTED)
        if st.outcome:
            t.append(f"  ✓ {st.outcome}", P.GREEN)
        self.query_one("#topbar", Static).update(t)

    @staticmethod
    def _upsert(table: DataTable, key: str, cells: dict) -> None:
        if key in table.rows:
            for col, val in cells.items():
                table.update_cell(key, col, val, update_width=True)
        else:
            table.add_row(*cells.values(), key=key)

    def _refresh_foragers(self) -> None:
        st = self.state
        table = self.query_one("#ftable", DataTable)
        canvas = self.query_one(HiveCanvas)
        for fid, fg in st.foragers.items():
            color = canvas.color_of(fid)
            rate = st.rate(fid)
            self._upsert(table, fid, {
                "id": Text(f"● {fid}", Style(color=color, bold=True)),
                "lead": Text(fg.lead[:48] + ("…" if len(fg.lead) > 48 else ""), P.CREAM),
                "status": status_text(fg.status),
                "phase": Text(fg.phase, P.AMBER if fg.phase == st.phase else P.MUTED),
                "budget": bar_text(fg.budget_fraction, 14, P.CORAL if fg.budget_fraction > 0.9 else color),
                "used": Text(f"{fg.budget_used}/{fg.budget_max or '?'}"),
                "rate": Text(f"{rate:.2f}", P.CORAL if rate > 1.0 else P.CREAM),
                "spark": spark_text(st.rate_series(fid, 30), color),
            })
        self._show_forager_detail()

    def _show_forager_detail(self) -> None:
        table = self.query_one("#ftable", DataTable)
        if not table.row_count:
            self.query_one("#fdetail", Static).update(Text("No foragers yet. Fan-out runs list leases from claims.md; "
                                                           "single sessions show up once events name a forager.", P.MUTED))
            return
        key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
        fg = self.state.foragers.get(key)
        if fg is None:
            return
        st = self.state
        hyps = [h for h in st.hypotheses.values() if h.forager == key]
        finds = [f for f in st.findings.values() if f.forager == key]
        color = self.query_one(HiveCanvas).color_of(key)
        t = Text()
        t.append(f"{fg.id}  ", Style(color=color, bold=True))
        t.append_text(status_text(fg.status))
        t.append(f"   claimed {fg.claimed_at}\n" if fg.claimed_at else "\n", P.MUTED)
        t.append(fg.lead + "\n", P.CREAM)
        if fg.notes:
            t.append(fg.notes + "\n", P.MUTED)
        t.append(f"\n{len(hyps)} hypotheses · ", P.MUTED)
        t.append(f"{sum(h.status == 'proven' for h in hyps)} proven · ", P.GREEN)
        t.append(f"{len(finds)} findings · ", P.GREEN)
        t.append(f"{len(fg.probe_times)} probes\n", P.MUTED)
        width = max(20, (self.size.width or 100) - 10)
        t.append_text(spark_text(st.rate_series(key, width, 3.0), color))
        t.append(f"\nprobe activity, last {width * 3}s (1 column = 3s)", P.MUTED)
        self.query_one("#fdetail", Static).update(t)

    @on(DataTable.RowHighlighted, "#ftable")
    def _fsel(self) -> None:
        self._show_forager_detail()

    # hypotheses ------------------------------------------------------------
    def _hyp_visible(self, h) -> bool:
        if self._hfilter_status and h.status != self._hfilter_status:
            return False
        if self._hfilter_text:
            hay = " ".join((h.id, h.family, h.text, h.forager or "", h.status)).lower()
            return self._hfilter_text in hay
        return True

    def _refresh_hyps(self) -> None:
        table = self.query_one("#htable", DataTable)
        canvas = self.query_one(HiveCanvas)
        for hid, h in self.state.hypotheses.items():
            visible = self._hyp_visible(h)
            if not visible:
                if hid in table.rows:
                    table.remove_row(hid)
                continue
            self._upsert(table, hid, {
                "id": Text(hid, P.CREAM),
                "forager": Text(h.forager or "-", canvas.color_of(h.forager) if h.forager else P.MUTED),
                "status": status_text(h.status),
                "bar": Text(h.impact_bar or "", P.AMBER),
                "family": Text(h.family, P.MUTED),
                "ev": Text(str(len(h.evidence)), P.MUTED),
                "text": Text(h.text, P.CREAM),
            })
        table._fit_text_column()
        self._show_hyp_detail()

    def _update_hstatus(self) -> None:
        t = Text("status: ", P.MUTED)
        t.append(self._hfilter_status or "all", P.AMBER)
        t.append("   (f cycles)", P.MUTED)
        self.query_one("#hstatus", Static).update(t)

    def _rebuild_hyps(self) -> None:
        self.query_one("#htable", DataTable).clear()
        self._refresh_hyps()
        self._update_hstatus()

    def _show_hyp_detail(self) -> None:
        table = self.query_one("#htable", DataTable)
        box = self.query_one("#hdetail", Static)
        if not table.row_count:
            box.update(Text("No hypotheses match.", P.MUTED))
            return
        key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
        h = self.state.hypotheses.get(key)
        if h is None:
            return
        t = Text()
        t.append(f"{h.id}  ", Style(color=P.CREAM, bold=True))
        t.append_text(status_text(h.status))
        if h.impact_bar:
            t.append(f"   {h.impact_bar} {IMPACT_NAMES.get(h.impact_bar, '')}", P.AMBER)
        t.append("\n\n")
        for label, val in (("family", h.family), ("hypothesis", h.text), ("origin fragment", h.fragment),
                           ("observable", h.observable)):
            if val:
                t.append(label.upper() + "\n", Style(color=P.MUTED, bold=True))
                t.append(val + "\n\n", P.CREAM)
        if h.evidence:
            t.append("EVIDENCE\n", Style(color=P.MUTED, bold=True))
            t.append(", ".join(h.evidence[:24]) + (" …" if len(h.evidence) > 24 else "") + "\n\n", P.AMBER_DIM)
        t.append("HISTORY\n", Style(color=P.MUTED, bold=True))
        for ts, status in h.history[-10:]:
            t.append(ts.strftime("%H:%M:%S  "), P.AMBER_DIM)
            t.append_text(status_text(status))
            t.append("\n")
        box.update(t)

    @on(DataTable.RowHighlighted, "#htable")
    def _hsel(self) -> None:
        self._show_hyp_detail()

    @on(Input.Changed, "#hfilter")
    def _hfilter(self, event: Input.Changed) -> None:
        self._hfilter_text = event.value.strip().lower()
        self._rebuild_hyps()

    # findings --------------------------------------------------------------
    def _refresh_findings(self) -> None:
        st = self.state
        self.query_one(ImpactGrid).set_state(st)
        table = self.query_one("#findtable", DataTable)
        canvas = self.query_one(HiveCanvas)
        for fid, f in st.findings.items():
            self._upsert(table, fid, {
                "id": Text(fid, Style(color=P.GREEN, bold=True)),
                "bar": Text(f.bar or "?", P.AMBER),
                "class": Text(f.cls[:60], P.CREAM),
                "forager": Text(f.forager or "-", canvas.color_of(f.forager) if f.forager else P.MUTED),
                "hyp": Text(f.hyp or "-", P.MUTED),
                "status": Text(f.status, P.GREEN),
            })
        self._show_finding_detail()

    def _show_finding_detail(self) -> None:
        table = self.query_one("#findtable", DataTable)
        box = self.query_one("#finddetail", Static)
        if not table.row_count:
            box.update(Text("No findings yet. Bar crossings land here with their discovery chain.", P.MUTED))
            return
        key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
        f = self.state.findings.get(key)
        if f is None:
            return
        h = self.state.hypotheses.get(f.hyp)
        t = Text()
        t.append(f"{f.id}  [{f.bar}] ", Style(color=P.GREEN, bold=True))
        t.append(f.cls + "\n", P.CREAM)
        if f.novelty:
            t.append(f"novelty: {f.novelty}\n", P.AMBER)
        t.append("\nDISCOVERY CHAIN\n", Style(color=P.MUTED, bold=True))
        if h:
            if h.fragment:
                t.append(f"  fragment   {h.fragment}\n", P.CREAM)
            t.append(f"  hypothesis {h.id}: {h.text}\n", P.CREAM)
            if h.evidence:
                t.append(f"  evidence   {h.evidence[0]} … {h.evidence[-1]} ({len(h.evidence)})\n", P.AMBER_DIM)
        else:
            t.append(f"  hypothesis {f.hyp or 'not linked'}\n", P.MUTED)
        box.update(t)

    @on(DataTable.RowHighlighted, "#findtable")
    def _findsel(self) -> None:
        self._show_finding_detail()

    # commons ---------------------------------------------------------------
    def _load_commons(self) -> None:
        tree = self.query_one("#ctree", Tree)
        tree.clear()
        tree.root.expand()
        self._commons = load_commons(self.commons_root) if self.commons_root else []
        if not self._commons:
            tree.root.set_label("commons (not loaded: pass --commons)")
            return
        tree.root.set_label(f"commons · {len(self._commons)} targets")
        today = date.today()
        for tgt in self._commons:
            crossings = sum(y.crossings for y in tgt.yields)
            node = tree.root.add(Text.assemble((tgt.name, Style(color=P.AMBER, bold=True)),
                                               (f"  {crossings}✶", P.GREEN)), data=("target", tgt, None))
            groups = (
                ("known-behaviors", "marks", tgt.known, P.TEAL),
                ("avoid", "aversion marks", tgt.avoid, P.CORAL),
                ("open-leads", "landmarks", tgt.leads, P.BLUE),
            )
            for name, kind, items, color in groups:
                g = node.add(Text.assemble((name, color), (f"  {len(items)} {kind}", P.MUTED)),
                             data=("group", tgt, name))
                for item in items:
                    text = item.text
                    label = Text(text[:60] if len(text) <= 60 else text[:59] + "…", P.CREAM)
                    if name == "open-leads":
                        stale = item.is_stale(today)
                        label.stylize(P.MUTED if stale or item.state in ("closed", "decayed") else P.CREAM)
                        label = Text.assemble(("◷ " if stale else "◆ ", P.CORAL if stale else P.BLUE), label)
                    g.add_leaf(label, data=("item", tgt, item))
            node.add_leaf(Text.assemble(("yields", P.AMBER), (f"  {len(tgt.yields)} families", P.MUTED)),
                          data=("yields", tgt, None))
            if tgt.claims:
                c = node.add(Text.assemble(("claims", P.VIOLET), (f"  {len(tgt.claims)} leases", P.MUTED)),
                             data=("group", tgt, "claims"))
                for cl in tgt.claims:
                    c.add_leaf(Text.assemble((cl.claimed_by + " ", P.AMBER), (cl.status, P.STATUS_STYLES.get(cl.status, P.CREAM))),
                               data=("item", tgt, cl))
        first = tree.root.children[0] if tree.root.children else None
        if first is not None:
            first.expand()
            self._plot_yields(first.data[1])

    def _plot_yields(self, tgt: CommonsTarget) -> None:
        self._plot_target = tgt
        rows = sorted(tgt.yields, key=lambda y: y.crossings)[-14:]
        title = f"{tgt.name}: yield gradient (bar crossings per fragment family)"
        self.query_one("#cplot", YieldChart).set_data(title, [(y.family, y.crossings) for y in rows])

    @on(Tree.NodeHighlighted, "#ctree")
    def _csel(self, event: Tree.NodeHighlighted) -> None:
        data = event.node.data
        if not data:
            return
        kind, tgt, item = data
        self._plot_yields(tgt)
        box = self.query_one("#cdetail", Static)
        t = Text()
        if kind == "item":
            if hasattr(item, "section"):
                t.append(item.section + "\n\n", P.MUTED)
                t.append(item.text, P.CREAM)
            elif hasattr(item, "group"):
                age = item.age_days(date.today())
                t.append(f"{item.group} · {item.state}", P.MUTED)
                if age is not None:
                    t.append(f" · {age} days old" + (" (stale)" if item.is_stale(date.today()) else ""),
                             P.CORAL if item.is_stale(date.today()) else P.MUTED)
                t.append("\n\n" + item.text, P.CREAM)
            else:  # claim
                t.append(f"{item.claimed_by}  {item.status}  budget {item.budget}  claimed {item.claimed_at}\n\n", P.AMBER)
                t.append(item.lead + "\n\n", P.CREAM)
                t.append(item.notes, P.MUTED)
        elif kind == "yields":
            for y in sorted(tgt.yields, key=lambda y: -y.crossings):
                t.append(f"{y.crossings:>2}✶ ", P.GREEN if y.crossings else P.MUTED)
                t.append(y.family + "\n", P.CREAM)
        elif kind == "target":
            t.append(f"{tgt.name}\n", Style(color=P.AMBER, bold=True))
            t.append(f"{len(tgt.known)} marks · {len(tgt.avoid)} aversion marks · {len(tgt.leads)} landmarks · "
                     f"{len(tgt.yields)} yield families · {len(tgt.claims)} leases", P.MUTED)
        else:
            t.append(f"{item}: expand to browse traces. Source: commons/{tgt.name}/{item}.md", P.MUTED)
        box.update(t)

    # ------------------------------------------------------------------ actions
    def action_tab(self, tab: str) -> None:
        self.query_one(TabbedContent).active = tab

    def action_toggle_pause(self) -> None:
        canvas = self.query_one(HiveCanvas)
        if self.replay is not None:
            if self.replay.done:
                self._reset_to(self.replay.seek(0))
                self.replay.paused = False
            else:
                self.replay.paused = not self.replay.paused
            canvas.paused = self.replay.paused
        elif self.live is not None:
            self.live_paused = not self.live_paused
            canvas.paused = self.live_paused
            if not self.live_paused and self._held:
                held, self._held = self._held, []
                self.ingest(held)
        self._refresh_topbar()

    def action_speed(self, factor: float) -> None:
        if self.replay is None:
            self.notify("Speed applies to replay mode.", severity="warning")
            return
        self.replay.speed = max(0.25, min(64.0, self.replay.speed * factor))
        self._refresh_topbar()

    def action_scrub(self, n: int) -> None:
        if self.replay is None:
            return
        self._reset_to(self.replay.step(n))

    def action_seek(self, index: int) -> None:
        if self.replay is None:
            return
        self._reset_to(self.replay.seek(len(self.replay.events) if index < 0 else index))

    def action_journal(self, delta: int) -> None:
        """Narrow (``delta < 0``) or widen (``delta > 0``) the research-journal pane."""
        split = self.query_one("#journal-split", PaneSplit)
        side = self.query_one("#side")
        side.styles.width = split._clamp(side.region.width + delta)

    def action_cycle_filter(self) -> None:
        opts = [None, *HYP_STATUSES]
        self._hfilter_status = opts[(opts.index(self._hfilter_status) + 1) % len(opts)]
        self.action_tab("hyps")
        self._rebuild_hyps()

    def action_focus_search(self) -> None:
        self.action_tab("hyps")
        self.query_one("#hfilter", Input).focus()

    def action_blur(self) -> None:
        self.set_focus(None)

    def action_reload_commons(self) -> None:
        self._load_commons()
        self.notify("Commons reloaded.")

    def action_wu(self) -> None:
        if isinstance(self.screen, WuScreen):
            return
        self.push_screen(WuScreen())

    def get_system_commands(self, screen):
        yield from super().get_system_commands(screen)
        for tab, title in zip(TABS, ("Hive", "Foragers", "Hypotheses", "Findings", "Commons")):
            yield SystemCommand(f"Go to {title}", f"Switch to the {title} view", lambda t=tab: self.action_tab(t))
        yield SystemCommand("Pause / resume", "Toggle playback (replay) or hold incoming events (live)",
                            self.action_toggle_pause)
        if self.replay is not None:
            yield SystemCommand("Replay faster", "Double replay speed", lambda: self.action_speed(2))
            yield SystemCommand("Replay slower", "Halve replay speed", lambda: self.action_speed(0.5))
            yield SystemCommand("Restart replay", "Jump to the first event", lambda: self.action_seek(0))
            yield SystemCommand("Jump to end", "Apply every event", lambda: self.action_seek(-1))
        for status in HYP_STATUSES:
            yield SystemCommand(f"Filter hypotheses: {status}", "Show only this status",
                                lambda s=status: self._set_status_filter(s))
        yield SystemCommand("Filter hypotheses: all", "Clear the status filter", lambda: self._set_status_filter(None))
        yield SystemCommand("Reload commons", "Re-read commons/<target>/*.md", self.action_reload_commons)

    def _set_status_filter(self, status: str | None) -> None:
        self._hfilter_status = status
        self.action_tab("hyps")
        self._rebuild_hyps()
