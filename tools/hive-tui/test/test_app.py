import json

from conftest import COMMONS
from rich.style import Style as RichStyle
from rich.text import Text
from textual import events as tevents
from textual.widgets import DataTable, TabbedContent

from hive import demo
from hive.sources import LiveSource, ReplaySource
from hive.ui.app import HiveApp
from hive.ui.hive_canvas import HiveCanvas
from hive.ui.widgets import HypTable, JournalLog, PaneSplit, YieldChart


async def test_every_view_mounts_in_replay():
    app = HiveApp(replay=ReplaySource(demo.build(), speed=64), commons=COMMONS)
    async with app.run_test(size=(160, 48)) as pilot:
        await pilot.pause(1.0)
        for key, tab in zip("12345", ("hive", "foragers", "hyps", "findings", "commons")):
            await pilot.press(key)
            await pilot.pause(0.1)
            assert app.query_one(TabbedContent).active == tab
        assert app.query_one("#ftable", DataTable).row_count == 3
        await pilot.press("end")
        await pilot.pause(0.3)
        assert app.replay.done and len(app.state.findings) == 3
        assert app.query_one("#findtable", DataTable).row_count == 3
        app.replay.paused = True  # freeze playback: at speed 64 the running replay outruns the next assertion
        await pilot.press("home")
        await pilot.pause(0.05)
        assert app.replay.index == 0


async def test_replay_controls():
    app = HiveApp(replay=ReplaySource(demo.build(), speed=1), commons=None)
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.press("space")
        assert app.replay.paused and app.query_one(HiveCanvas).paused
        await pilot.press("plus")
        assert app.replay.speed == 2
        await pilot.press("minus", "minus")
        assert app.replay.speed == 0.5
        await pilot.press("right_square_bracket")
        assert app.replay.index >= 25


async def test_journal_rewraps_when_widened():
    app = HiveApp(replay=ReplaySource(demo.build(), speed=1), commons=None)
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.pause(0.5)
        app.replay.paused = True  # freeze state so the line counts below are stable
        app._dirty = False
        log = app.query_one("#log", JournalLog)
        assert log._sources  # the replay already wrote journal lines
        w0 = log.scrollable_content_region.width
        log.write(Text("W" * (2 * w0 + 5)))  # 3 lines at w0, 2 at w0+4
        await pilot.pause(0.4)  # flush + rewrap timers

        def w_lines():
            return [s for s in log.lines if "W" in s.text and set(s.text) <= {"W", " "}]

        assert len(w_lines()) == 3  # wrapped at the pane width, not RichLog's 78
        assert all(s.cell_length <= log.scrollable_content_region.width for s in log.lines)

        await pilot.press(">")  # widen the journal pane by 4
        await pilot.pause(0.4)
        assert log.scrollable_content_region.width == w0 + 4
        assert len(w_lines()) == 2  # the re-wrap took the new width into account

        await pilot.press("<")  # and back to the default
        await pilot.pause(0.4)
        assert log.scrollable_content_region.width == w0
        assert len(w_lines()) == 3


async def test_journal_divider_drag():
    """Drag routed the way a real terminal routes it: through the screen's hit-testing."""
    app = HiveApp(replay=ReplaySource(demo.build(), speed=1), commons=None)
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.pause(0.3)
        app.replay.paused = True
        split = app.query_one("#journal-split", PaneSplit)
        side = app.query_one("#side")
        w0 = side.region.width
        # aim at the middle of the divider: it must be a full-height hotspot
        cx, cy = split.region.x, split.region.y + split.region.height // 2
        assert split.region.height > 10  # (regression guard: it once rendered 1 cell tall)

        def fwd(kind, x, button):
            args = dict(widget=split, delta_x=0, delta_y=0,
                        button=button, shift=False, meta=False, ctrl=False, style=RichStyle())
            app.screen._forward_event(tevents.__dict__[kind](x=x, y=cy, screen_x=x, screen_y=cy, **args))

        fwd("MouseDown", cx, 1)
        await pilot.pause(0.1)
        assert app.mouse_captured is split  # the press actually grabbed the divider
        fwd("MouseMove", cx - 10, 1)
        await pilot.pause(0.2)
        assert side.region.width == w0 + 10

        fwd("MouseUp", cx - 10, 0)
        await pilot.pause(0.1)
        assert app.mouse_captured is None

        cx = split.region.x  # the divider moved after the first drag; re-aim at it
        drag_to = cx + (w0 + 10 - 20)  # drag right far enough to hit the 24-cell floor
        fwd("MouseDown", cx, 1)
        await pilot.pause(0.1)  # let the capture be processed before the move is routed
        fwd("MouseMove", drag_to, 1)
        fwd("MouseUp", drag_to, 0)
        await pilot.pause(0.2)
        assert side.region.width == 24


async def test_hyp_detail_pane_resizes():
    app = HiveApp(replay=ReplaySource(demo.build(), speed=1), commons=None)
    async with app.run_test(size=(220, 40)) as pilot:
        await pilot.pause(0.3)
        await pilot.press("3")  # the pane is only laid out once its tab is active
        await pilot.pause(0.3)
        detail = app.query_one("#hdetail")
        split = app.query_one("#hyps-split", PaneSplit)
        w0 = detail.region.width
        cx, cy = split.region.x, split.region.y + split.region.height // 2

        def fwd(kind, x):
            app.screen._forward_event(tevents.__dict__[kind](widget=split, x=x, y=cy, screen_x=x, screen_y=cy,
                                                             delta_x=0, delta_y=0,
                                                             button=1 if kind != "MouseUp" else 0,
                                                             shift=False, meta=False, ctrl=False,
                                                             style=RichStyle()))

        fwd("MouseDown", cx)
        await pilot.pause(0.1)
        fwd("MouseMove", cx - 12)
        fwd("MouseUp", cx - 12)
        await pilot.pause(0.2)
        assert detail.region.width == w0 + 12


async def test_hyp_table_text_column_fills_width():
    app = HiveApp(replay=ReplaySource(demo.build(), speed=64), commons=None)
    async with app.run_test(size=(220, 40)) as pilot:
        await pilot.pause(0.6)
        app.replay.paused = True
        app._dirty = False
        table = app.query_one(HypTable)
        assert table.rows  # the replay produced hypotheses
        await pilot.press("3")  # the pane is only laid out once its tab is active
        await pilot.pause(0.3)

        def text_width():
            return table.columns[table._text_key].width

        w1 = text_width()
        assert w1 > HypTable.MIN_TEXT_WIDTH
        assert table.virtual_size.width <= table.scrollable_content_region.width + 1  # no horizontal overflow

        await pilot.resize_terminal(300, 40)
        await pilot.pause(0.3)
        assert text_width() > w1  # the hypothesis column grew with the window

        await pilot.resize_terminal(160, 40)
        await pilot.pause(0.3)
        assert text_width() < w1  # and shrank again


async def test_commons_chart_wraps_labels():
    app = HiveApp(replay=ReplaySource(demo.build(), speed=1), commons=COMMONS)
    async with app.run_test(size=(166, 40)) as pilot:
        await pilot.pause(0.4)
        await pilot.press("5")  # the commons pane is only laid out once its tab is active
        await pilot.pause(0.3)
        app.replay.paused = True
        chart = app.query_one("#cplot", YieldChart)
        assert app._plot_target is not None and app._plot_target.yields
        longest = max((y.family for y in app._plot_target.yields), key=len)

        rendered = chart.render().plain
        joined = "".join(rendered.split())
        assert "".join(longest.split()) in joined  # the longest name is fully present, wrapped
        assert "…" not in rendered  # nothing elided
        assert any(line.count("█") for line in rendered.splitlines())  # bars drawn


async def test_journal_survives_tab_switch():
    """Lines written while the Hive tab is hidden (or a rewrap timer that fires
    there) render at width 0; returning to the tab must repair them."""
    app = HiveApp(replay=ReplaySource(demo.build(), speed=64), commons=None)
    async with app.run_test(size=(166, 40)) as pilot:
        await pilot.pause(0.5)
        app.replay.paused = True
        log = app.query_one("#log", JournalLog)
        before = len(log.lines)
        assert before and max(s.cell_length for s in log.lines) > 30

        await pilot.press("3")  # switch away from the Hive tab
        await pilot.pause(0.2)
        log.write(Text("X" * 100))  # arrives while the log has a zero-size region
        await pilot.pause(0.2)
        await pilot.press("1")  # back to the Hive tab
        await pilot.pause(0.4)  # on_show rewrap + timers

        assert len(log.lines) > before  # the new line is there…
        assert min(s.cell_length for s in log.lines) > 2  # …nothing wrapped into single columns


async def test_live_append_updates_dashboard(run_dir):
    app = HiveApp(live=LiveSource(run_dir), commons=None)
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.pause(0.5)
        assert len(app.state.hypotheses) == 3
        with (run_dir / "events.jsonl").open("a", encoding="utf-8") as fh:
            for i in range(3):
                fh.write(json.dumps({"ts": f"2026-12-07T14:01:0{i}Z", "type": "hyp.new", "forager": "F-7",
                                     "id": f"H-LIVE-{i}", "family": "live family"}) + "\n")
        for _ in range(150):  # watchfiles debounce + flush interval; generous
            # ceiling — under heavy machine load (MinIO/ollama churning) the
            # debounce has exceeded 4 s; we break as soon as it lands anyway.
            await pilot.pause(0.1)
            if len(app.state.hypotheses) == 6:
                break
        assert len(app.state.hypotheses) == 6
        await pilot.press("3")
        await pilot.pause(0.3)
        assert app.query_one("#htable", DataTable).row_count == 6
        assert "F-7" in app.state.foragers


async def test_journal_survives_repeated_hidden_writes():
    """Stress the repair: several hide/write/show cycles while a live run keeps
    writing. Every write that lands at zero width must be re-wrapped once the
    Hive tab is visible again — no one-character strips may survive."""
    app = HiveApp(replay=ReplaySource(demo.build(), speed=1), commons=None)
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.pause(0.4)
        app.replay.paused = True
        app._dirty = False
        log = app.query_one("#log", JournalLog)
        for cycle in range(4):
            await pilot.press("3")  # leave the Hive tab
            await pilot.pause(0.05)
            log.write(Text(f"hidden-write-{cycle} " + "Y" * 120))  # lands at width 0
            await pilot.pause(0.05)
            await pilot.press("1")  # return
            await pilot.pause(0.3)  # on_show + rewrap timers
        await pilot.pause(0.3)
        assert log.lines, "log must have content"
        assert all(s.cell_length > 2 for s in log.lines), \
            f"one-character strips survived: {[s.text[:20] for s in log.lines if s.cell_length <= 2][:5]}"
        assert any("hidden-write-3" in s.text for s in log.lines)
