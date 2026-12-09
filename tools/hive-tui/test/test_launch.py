"""hive.launch ladder: injected env / PATH / subprocess seams, no real spawning.

The ladder (GUI-first, then tmux, then manual) is decided per platform with
patchable seams — ``which``, ``run``, ``popen_detached``, the Windows focus
pair, and ``time.sleep`` — so every branch is exercised without opening
anything. The payload contract (watch-tui.sh / watch-tui.ps1, interpreter as
the first quoted token) is validated before any branch runs.
"""

import re
import shlex
from pathlib import Path

import pytest

from hive import launch


def make_payload(tmp_path, target="memcached", create_interp=True):
    """Run dir + watch-tui.sh per the fixed payload shape; the interpreter
    path the script quotes exists under tmp_path unless create_interp=False."""
    venv_py = tmp_path / "venv" / "bin" / "python"
    if create_interp:
        venv_py.parent.mkdir(parents=True, exist_ok=True)
        venv_py.write_text("")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    payload = run_dir / "watch-tui.sh"
    payload.write_text(
        "#!/bin/sh\n"
        "# hive-tui watch command (regenerate if the TUI install moves)\n"
        f'exec "{venv_py}" -m hive \\\n'
        f'  "{run_dir}" --commons "{run_dir}/commons" --target {target}\n')
    return run_dir, payload


def make_ps1_payload(tmp_path, create_interp=True):
    """The Windows sibling, quoting a (POSIX-existing) interpreter path."""
    venv_py = tmp_path / "venv" / "Scripts" / "python.exe"
    if create_interp:
        venv_py.parent.mkdir(parents=True, exist_ok=True)
        venv_py.write_text("")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    payload = run_dir / "watch-tui.ps1"
    payload.write_text(f'& "{venv_py}" -m hive `\n  "{run_dir}" --target memcached\n')
    return run_dir, payload


class Recorder:
    """Both subprocess seams: records argv, returns canned stdout."""

    def __init__(self, stdout=""):
        self.cmds = []
        self.stdout = stdout

    def run(self, cmd, *, timeout=None):
        self.cmds.append(("run", cmd))
        class R:
            returncode = 0  # a successful run, like a real CompletedProcess
        r = R()
        r.stdout = self.stdout
        return r

    def popen_detached(self, cmd):
        self.cmds.append(("popen", cmd))


def fake_which(*positional, **available):
    names = set(positional) | set(available)
    return lambda name: f"/usr/bin/{name}" if name in names else None


def env(**kw):
    return kw


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(launch.time, "sleep", lambda *_: None)


# -- payload resolution and validation ----------------------------------------

def test_missing_payload_is_exit_two(tmp_path):
    msg, code = launch.open_watch(tmp_path / "run", "linux", None)
    assert code == 2 and "No payload" in msg and "watch-tui.sh" in msg


def test_stale_interpreter_is_exit_two(tmp_path):
    run_dir, _ = make_payload(tmp_path, create_interp=False)
    msg, code = launch.open_watch(run_dir, "linux", None)
    assert code == 2 and "Payload is stale" in msg and str(tmp_path) in msg


def test_payload_shape_without_quoted_interpreter(tmp_path):
    run_dir, payload = make_payload(tmp_path)
    payload.write_text("#!/bin/sh\nexec python -m hive\n")
    msg, code = launch.open_watch(run_dir, "linux", None)
    assert code == 2 and "no interpreter path" in msg


def test_windows_missing_payload_names_ps1(tmp_path):
    msg, code = launch.open_watch(tmp_path / "run", "windows", None)
    assert code == 2 and "watch-tui.ps1" in msg


def test_manual_command_forms(tmp_path):
    run_dir, payload = make_payload(tmp_path)
    assert launch.manual_command(payload, "linux") == f"sh {shlex.quote(str(payload))}"
    assert launch.manual_command(payload, "windows") == f"& '{payload}'"


def test_target_parsed_from_payload_for_naming(tmp_path):
    run_dir, payload = make_payload(tmp_path, target="redis")
    rec = Recorder(stdout="")
    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(tmux=True),
                                  run=rec.run, popen_detached=rec.popen_detached,
                                  env=env())  # no GUI, not in tmux → detached session
    assert code == 0 and "attach -t hive-redis" in msg


# -- the ladder, POSIX side -----------------------------------------------------

def test_niri_branch_spawns_and_restores_focus(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder(stdout="Window ID 504: (focused)")
    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(
        niri=True, konsole=True), run=rec.run, popen_detached=rec.popen_detached,
        env=env(XDG_CURRENT_DESKTOP="niri", DISPLAY=":0"))
    assert code == 0 and "konsole" in msg and "Focus restored." in msg
    popped = next(argv for kind, argv in rec.cmds if kind == "popen")
    assert popped[0] == "konsole" and "sh" in popped
    focused = next(argv for kind, argv in rec.cmds
                   if kind == "run" and "focus-window" in argv)
    assert "--id" in focused and "504" in focused


def test_niri_branch_survives_restore_failure(tmp_path):
    """IPC answers the focus read, then dies on the restore: window still opens."""
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder(stdout="Window ID 504: (focused)")

    def flaky(cmd, *, timeout=None):
        if "action" in cmd:
            raise TimeoutError(cmd)
        return rec.run(cmd, timeout=timeout)

    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(
        niri=True, konsole=True), run=flaky, popen_detached=rec.popen_detached,
        env=env(XDG_CURRENT_DESKTOP="niri", DISPLAY=":0"))
    assert code == 0 and "focus restore failed" in msg


def test_niri_branch_survives_ipc_read_failure(tmp_path):
    """No focused-window answer at all: still spawn, skip the restore note."""
    run_dir, _ = make_payload(tmp_path)

    def dead_ipc(cmd, *, timeout=None):
        raise TimeoutError(cmd)

    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(
        niri=True, konsole=True), run=dead_ipc, popen_detached=Recorder().popen_detached,
        env=env(XDG_CURRENT_DESKTOP="niri", DISPLAY=":0"))
    assert code == 0 and "konsole" in msg


def test_kitty_keep_focus_beats_gui_spawn(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder(stdout="[]")  # remote-control probe answers
    msg, code = launch.open_watch(
        run_dir, "linux", None, which=fake_which(niri=False, kitten=True, kitty=True),
        run=rec.run, popen_detached=rec.popen_detached,
        env=env(WAYLAND_DISPLAY="wayland-0", KITTY_WINDOW_ID="1"))
    assert code == 0 and "kitty" in msg and "focus stays here" in msg
    assert not any(kind == "popen" for kind, _ in rec.cmds)
    launch_cmd = next(argv for kind, argv in rec.cmds if "--keep-focus" in argv)
    assert launch_cmd[:3] == ["kitten", "@", "launch"]


def test_kitty_probe_failure_falls_through(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()

    def probe_fails(cmd, *, timeout=None):
        if "ls" in cmd:
            raise TimeoutError("no remote control")
        return rec.run(cmd, timeout=timeout)

    msg, code = launch.open_watch(
        run_dir, "linux", None, which=fake_which(niri=False, kitten=True, kitty=True),
        run=probe_fails, popen_detached=rec.popen_detached,
        env=env(WAYLAND_DISPLAY="wayland-0", KITTY_WINDOW_ID="1"))
    # remote control off → keep-focus is out; the ladder falls to the generic
    # GUI rung, which picks kitty again (in-session marker) with a focus warning
    assert code == 0 and "kitty" in msg and "focus moves" in msg


def test_kitty_probe_nonzero_exit_also_falls_through(tmp_path):
    """The live-found bug: `kitten @ ls` can fail CLEANLY (rc != 0 — no tty,
    remote control off). That must fall through, not report fake success."""
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder(stdout="")

    class R:
        returncode = 1
        stdout = ""

    def clean_fail(cmd, *, timeout=None):
        rec.cmds.append(("run", cmd))
        return R()

    msg, code = launch.open_watch(
        run_dir, "linux", None, which=fake_which(niri=False, kitten=True, kitty=True),
        run=clean_fail, popen_detached=rec.popen_detached,
        env=env(WAYLAND_DISPLAY="wayland-0", KITTY_WINDOW_ID="1"))
    assert code == 0 and "focus moves" in msg
    assert not any("launch" in " ".join(argv) for _, argv in rec.cmds)  # never fired keep-focus


def test_x11_branch_restores_via_xdotool(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder(stdout="12345")
    msg, code = launch.open_watch(
        run_dir, "linux", None, which=fake_which(konsole=True, xdotool=True),
        run=rec.run, popen_detached=rec.popen_detached, env=env(DISPLAY=":0"))
    assert code == 0 and "Focus restored." in msg
    assert any("windowactivate" in " ".join(argv) for _, argv in rec.cmds)


def test_generic_wayland_warns_about_focus(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(
        run_dir, "linux", None, which=fake_which(konsole=True),
        run=rec.run, popen_detached=rec.popen_detached,
        env=env(WAYLAND_DISPLAY="wayland-0"))  # no niri, no kitten probe
    assert code == 0 and "focus moves" in msg


def test_tmux_in_session_uses_new_window(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(tmux=True),
                                  run=rec.run, popen_detached=rec.popen_detached,
                                  env=env(TMUX="/tmp/tmux-0/default,1,0"))
    assert code == 0 and "tmux window 'hive'" in msg and "did not take focus" in msg
    new_window = next(argv for kind, argv in rec.cmds if "new-window" in argv)
    assert "-d" in new_window and "sh" in new_window


def test_no_gui_detached_tmux_session_prints_attach(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(tmux=True),
                                  run=rec.run, popen_detached=rec.popen_detached, env=env())
    assert code == 0 and "attach -t hive-memcached" in msg
    new_session = next(argv for kind, argv in rec.cmds if "new-session" in argv)
    assert "-d" in new_session and "hive-memcached" in new_session


def test_tmux_missing_prints_manual(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which(),
                                  run=rec.run, popen_detached=rec.popen_detached, env=env())
    assert code == 1 and msg.startswith("MANUAL:") and "watch-tui.sh" in msg
    assert not rec.cmds  # nothing was spawned


def test_wsl_uses_wt_interop(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "linux", None, which=fake_which("wt.exe"),
                                  run=rec.run, popen_detached=rec.popen_detached,
                                  env=env(APIARY_LAUNCH_OS="wsl", WSL_DISTRO_NAME="Ubuntu"))
    assert code == 0 and "Windows Terminal" in msg
    popped = next(argv for kind, argv in rec.cmds if kind == "popen")
    assert popped[0] == "wt.exe" and "wsl.exe" in popped and "Ubuntu" in popped


# -- macOS (decision + generated AppleScript; osascript is the seam) ------------

def test_macos_terminal_app_reactivates_frontmost(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "macos", None, which=fake_which(osascript=True),
                                  run=rec.run, popen_detached=rec.popen_detached)
    assert code == 0 and "Terminal.app" in msg and "re-activated" in msg
    script = next(argv for kind, argv in rec.cmds if argv[:1] == ["osascript"])[2]
    assert "frontmost is true" in script and "do script" in script and "frontApp to activate" in script


def test_macos_iterm2_tab_selects_original_back(tmp_path, monkeypatch):
    run_dir, _ = make_payload(tmp_path)
    real_isdir = Path.is_dir
    monkeypatch.setattr(Path, "is_dir",
                        lambda self: True if self.name == "iTerm.app" else real_isdir(self))
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "macos", None, which=fake_which(osascript=True),
                                  run=rec.run, popen_detached=rec.popen_detached)
    assert code == 0 and "iTerm2" in msg and "stays selected" in msg
    script = next(argv for kind, argv in rec.cmds if argv[:1] == ["osascript"])[2]
    assert "activate" not in script and "select origTab" in script


def test_macos_without_osascript_prints_manual(tmp_path):
    run_dir, _ = make_payload(tmp_path)
    rec = Recorder()
    msg, code = launch.open_watch(run_dir, "macos", None, which=fake_which(),
                                  run=rec.run, popen_detached=rec.popen_detached)
    assert code == 1 and msg.startswith("MANUAL:")
    assert not rec.cmds


# -- Windows (decision only; ctypes and spawning are seams) ----------------------

def test_windows_wt_branch_restores_focus(tmp_path):
    run_dir, payload = make_ps1_payload(tmp_path)
    rec = Recorder()
    order = []
    monkey_get = lambda: (order.append("get"), 42)[1]
    monkey_set = lambda h: (order.append(("set", h)), True)[1]
    get_save, set_save = launch._win_fg_get, launch._win_fg_set
    launch._win_fg_get, launch._win_fg_set = monkey_get, monkey_set
    try:
        msg, code = launch.open_watch(run_dir, "windows", None, which=fake_which("wt.exe"),
                                      run=rec.run, popen_detached=rec.popen_detached)
    finally:
        launch._win_fg_get, launch._win_fg_set = get_save, set_save
    assert code == 0 and "focus restored" in msg
    popped = next(argv for kind, argv in rec.cmds if kind == "popen")
    assert popped[0] == "wt.exe" and "-File" in popped
    assert order[0] == "get" and order[-1] == ("set", 42)


def test_windows_wt_focus_restore_denied_is_admitted(tmp_path):
    """Live finding: Windows refuses SetForegroundWindow from a background
    process (foreground-lock) — the message must admit it, not claim success."""
    run_dir, payload = make_ps1_payload(tmp_path)
    rec = Recorder()
    get_save, set_save = launch._win_fg_get, launch._win_fg_set
    launch._win_fg_get, launch._win_fg_set = (lambda: 42), (lambda h: False)
    try:
        msg, code = launch.open_watch(run_dir, "windows", None, which=fake_which("wt.exe"),
                                      run=rec.run, popen_detached=rec.popen_detached)
    finally:
        launch._win_fg_get, launch._win_fg_set = get_save, set_save
    assert code == 0 and "kept focus" in msg and "focus restored" not in msg


def test_windows_without_wt_runs_minimized(tmp_path):
    run_dir, payload = make_ps1_payload(tmp_path)
    rec = Recorder()
    get_save, set_save = launch._win_fg_get, launch._win_fg_set
    launch._win_fg_get, launch._win_fg_set = (lambda: 0), (lambda h: None)
    try:
        msg, code = launch.open_watch(run_dir, "windows", None, which=fake_which(),
                                      run=rec.run, popen_detached=rec.popen_detached)
    finally:
        launch._win_fg_get, launch._win_fg_set = get_save, set_save
    assert code == 0 and "minimized" in msg
    assert any("Start-Process" in " ".join(argv) for kind, argv in rec.cmds if kind == "run")


# -- dry run / CLI ----------------------------------------------------------------

def test_cli_dry_run_launches_nothing(tmp_path, capsys):
    make_payload(tmp_path)
    assert launch.main([str(tmp_path / "run"), "--dry-run"]) == 0
    assert "would" in capsys.readouterr().out


def test_cli_missing_payload_exit_code(tmp_path, capsys):
    assert launch.main([str(tmp_path / "run"), "--dry-run"]) == 2
