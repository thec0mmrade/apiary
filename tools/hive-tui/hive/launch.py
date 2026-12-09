"""hive.launch — open the hive watch window on the user's behalf.

Offered by the orchestrator once a run is watchable (see prompts/ → the
Open-the-hive section). The launcher never re-derives TUI arguments: the
payload is the run dir's own ``watch-tui.sh`` / ``watch-tui.ps1`` (the
same pair the watch-command section teaches), so the watch contract and the
launch contract can't drift apart. The launcher validates the payload first
— a window that opens and dies on a stale venv path is worse than a printed
command — then climbs the ladder:

1. GUI terminal (the desktop case). Focus is handled remember-and-restore
   where an API exists: a compositor window-management IPC
   (``focus-window`` by id), iTerm2 (tab creation without ``activate``),
   kitty remote control (``--keep-focus``), X11 via xdotool. Plain Wayland
   has no such API and other apps do the same thing we do: spawn, then say
   plainly that focus moves. Terminal.app activates on ``do script``, so
   the previously frontmost app is re-activated after.
2. tmux — ``new-window -d`` inside a session never takes focus; detached
   when not in one (attach line printed).
3. Manual — the exact command, printed. Exit codes: 0 opened, 1 could not
   (manual printed), 2 payload problem.

Platform branches for macOS and Wayland compositors without such an IPC
are written from the reference behavior of other tools (launch-session.sh
et al.) but are only unit-tested here — no such machine is in this repo's
verification loop, and the docstring says so where it matters.
"""

from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

_OSA_TIMEOUT = 25  # AppleScript answered-or-not, like other tools do it
_KITTY_PROBE_TIMEOUT = 3
_POSIX_TERMINALS = ("gnome-terminal", "konsole", "xfce4-terminal", "kitty",
                    "wezterm", "alacritty", "x-terminal-emulator", "xterm")


# -- payload -----------------------------------------------------------------

def resolve_payload(run_dir: Path, os_kind: str) -> Path | None:
    """The platform sibling the watch-command section teaches."""
    name = "watch-tui.ps1" if os_kind == "windows" else "watch-tui.sh"
    p = run_dir / name
    return p if p.is_file() else None


def payload_interpreter(payload: Path) -> str | None:
    """First double-quoted token in the payload — the venv python, per the
    fixed payload shape. None when the script doesn't match the shape."""
    try:
        m = re.search(r'"([^"]+)"', payload.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return None
    return m.group(1) if m else None


def manual_command(payload: Path, os_kind: str) -> str:
    if os_kind == "windows":
        return f"& '{payload}'"
    return f"sh {shlex.quote(str(payload))}"


# -- subprocess seams (tests patch these) ------------------------------------

def _run(cmd: list[str], *, timeout: float | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def _popen_detached(cmd: list[str]) -> None:
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     stdin=subprocess.DEVNULL, start_new_session=True)


# -- helpers -----------------------------------------------------------------

def _first_installed(terminals, which) -> str | None:
    for t in terminals:
        if which(t):
            return t
    return None


def _in_terminal_env(env: dict) -> str | None:
    """The GUI terminal this process is (probably) sitting in."""
    for marker, term in (("KITTY_WINDOW_ID", "kitty"), ("KONSOLE_VERSION", "konsole"),
                         ("GNOME_TERMINAL_SCREEN", "gnome-terminal"),
                         ("WEZTERM_PANE", "wezterm")):
        if env.get(marker):
            return term
    return None


def _spawn_cmd(term: str, payload: Path, run_dir: Path) -> list[str]:
    """POSIX GUI terminals: how each takes a command (spawned detached)."""
    p = str(payload)
    d = str(run_dir)
    if term == "gnome-terminal":
        return ["gnome-terminal", "--tab", f"--working-directory={d}", "--", "sh", p]
    if term == "konsole":
        return ["konsole", "--new-tab", "--workdir", d, "-e", "sh", p]
    if term == "xfce4-terminal":
        return ["xfce4-terminal", "--tab", f"--working-directory={d}", "-x", "sh", p]
    if term == "kitty":
        return ["kitty", "--directory", d, "sh", p]
    if term == "wezterm":
        return ["wezterm", "start", "--cwd", d, "--", "sh", p]
    if term == "alacritty":
        return ["alacritty", "--working-directory", d, "-e", "sh", p]
    return [term, "-e", "sh", p]  # xterm, x-terminal-emulator, anything -e shaped


# -- Linux / WSL --------------------------------------------------------------

def _open_linux(env: dict, payload: Path, run_dir: Path, force: str | None,
                which, run, popen_detached) -> tuple[str, str | None]:
    """Returns (message, exit_code). WSL first (wt.exe interop), then the GUI
    rung with per-compositor focus handling, then tmux, then manual."""
    target = _target_of(payload) or "hive"

    if env.get("APIARY_LAUNCH_OS") == "wsl" or Path("/proc/version").is_file() \
            and "microsoft" in Path("/proc/version").read_text().lower():
        if which("wt.exe"):
            distro = ["-d", env["WSL_DISTRO_NAME"]] if env.get("WSL_DISTRO_NAME") else []
            popen_detached(["wt.exe", "-w", "0", "new-tab", "--title", f"hive: {target}",
                            "wsl.exe", *distro, "--", "sh", str(payload)])
            return (f"Opened a Windows Terminal tab running the dashboard (target {target}).", 0)
        return _open_tmux(payload, run_dir, target, env, which, run, popen_detached)

    in_gui = bool(env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"))
    if not in_gui:
        return _open_tmux(payload, run_dir, target, env, which, run, popen_detached)

    # 3a — niri: native remember-and-restore over IPC
    if env.get("XDG_CURRENT_DESKTOP") == "niri" and which("niri"):
        try:
            out = run(["niri", "msg", "focused-window"], timeout=5).stdout
            m = re.search(r"Window ID (\d+)", out)
            prev = int(m.group(1)) if m else None
        except Exception:
            prev = None
        term = force or _in_terminal_env(env) or _first_installed(_POSIX_TERMINALS, which)
        if term:
            popen_detached(_spawn_cmd(term, payload, run_dir))
            note = ""
            if prev is not None:
                time.sleep(0.8)
                try:
                    run(["niri", "msg", "action", "focus-window", "--id", str(prev)], timeout=5)
                    note = " Focus restored."
                except Exception:
                    note = " (focus restore failed.)"
            return (f"Opened {term} running the dashboard (target {target}).{note}", 0)

    # 3b — kitty with remote control on: native keep-focus tab
    if not force and env.get("KITTY_WINDOW_ID") and which("kitten"):
        try:
            if run(["kitten", "@", "ls"], timeout=_KITTY_PROBE_TIMEOUT).returncode != 0:
                raise RuntimeError("kitty remote control off")  # a clean nonzero is a NO, not a crash
            r = run(["kitten", "@", "launch", "--type=tab", "--keep-focus",
                     "--cwd", str(run_dir), "sh", str(payload)], timeout=10)
            if r.returncode != 0:
                raise RuntimeError("kitten launch failed")
            return (f"Opened a background kitty tab running the dashboard (target {target}); focus stays here.", 0)
        except Exception:
            pass  # remote control off, no tty, or probe failed — fall through

    # 3c — pure X11: xdotool remember-and-restore
    if env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
        term = force or _in_terminal_env(env) or _first_installed(_POSIX_TERMINALS, which)
        if term:
            prev = None
            if which("xdotool"):
                try:
                    out = run(["xdotool", "getactivewindow"], timeout=5).stdout.strip()
                    prev = int(out) if out else None
                except Exception:
                    prev = None
            popen_detached(_spawn_cmd(term, payload, run_dir))
            note = " Focus restored." if prev is not None else " Focus moves to the new window."
            if prev is not None:
                time.sleep(0.8)
                try:
                    run(["xdotool", "windowactivate", str(prev)], timeout=5)
                except Exception:
                    note = " (focus restore failed.)"
            return (f"Opened {term} running the dashboard (target {target}).{note}", 0)

    # 3d — other Wayland: no focus API exists; spawn and say so
    term = force or _in_terminal_env(env) or _first_installed(_POSIX_TERMINALS, which)
    if term:
        popen_detached(_spawn_cmd(term, payload, run_dir))
        return (f"Opened {term} running the dashboard (target {target}) — focus moves to it.", 0)

    return _open_tmux(payload, run_dir, target, env, which, run, popen_detached)


def _open_tmux(payload: Path, run_dir: Path, target: str, env: dict, which, run, popen_detached) -> tuple[str, str | None]:
    if not which("tmux"):
        return (f"MANUAL: sh {shlex.quote(str(payload))}", 1)
    try:
        if env.get("TMUX"):
            run(["tmux", "new-window", "-d", "-n", "hive", "-c", str(run_dir), "sh", str(payload)], timeout=10)
            return ("Opened tmux window 'hive' — it did not take focus.", 0)
        name = f"hive-{target}"
        try:
            run(["tmux", "new-session", "-d", "-s", name, "-c", str(run_dir), "sh", str(payload)], timeout=10)
        except subprocess.CalledProcessError:  # name taken — suffix
            name = f"{name}-{int(time.time()) % 1000:03d}"
            run(["tmux", "new-session", "-d", "-s", name, "-c", str(run_dir), "sh", str(payload)], timeout=10)
        return (f"Started detached tmux session '{name}'; attach with: tmux attach -t {name}", 0)
    except Exception:
        return (f"MANUAL: sh {shlex.quote(str(payload))}", 1)


# -- macOS --------------------------------------------------------------------

def _open_macos(payload: Path, run_dir: Path, force: str | None, which, run) -> tuple[str, str | None]:
    if not which("osascript"):
        return (f"MANUAL: sh {shlex.quote(str(payload))}", 1)
    as_cmd = f"exec sh {shlex.quote(str(payload))}"
    as_cmd = as_cmd.replace("\\", "\\\\").replace('"', '\\"')
    pick = force or ("iterm" if Path("/Applications/iTerm.app").is_dir()
                     or Path.home().joinpath("Applications/iTerm.app").is_dir() else "terminal")
    if pick == "iterm":
        script = ('tell application "iTerm"\n'
                  'if (count of windows) > 0 then\n'
                  'tell current window\n'
                  'set origTab to current tab\n'
                  'set newTab to (create tab with default profile)\n'
                  'tell current session of newTab to write text "%s"\n'
                  'select origTab\n'
                  'end tell\n'
                  'else\n'
                  'tell current session of (create window with default profile) to write text "%s"\n'
                  'end if\n'
                  'end tell') % (as_cmd, as_cmd)
    else:
        script = ('tell application "System Events" to set frontApp to name of first application process whose frontmost is true\n'
                  'tell application "Terminal" to do script "%s"\n'
                  'tell application frontApp to activate') % as_cmd
    try:
        run(["osascript", "-e", script], timeout=_OSA_TIMEOUT)
    except Exception:
        return (f"MANUAL: sh {shlex.quote(str(payload))}", 1)
    if pick == "iterm":
        return ("Opened an iTerm2 tab running the dashboard; your current tab stays selected.", 0)
    return ("Opened Terminal.app running the dashboard; the previous frontmost app was re-activated.", 0)


# -- Windows ------------------------------------------------------------------

def _win_fg_get() -> int:  # tests patch this pair; real impl needs Windows
    import ctypes
    return ctypes.windll.user32.GetForegroundWindow()  # type: ignore[union-attr]


def _win_fg_set(handle: int) -> bool:
    import ctypes
    return bool(ctypes.windll.user32.SetForegroundWindow(handle))  # type: ignore[union-attr]


def _open_windows(payload: Path, run_dir: Path, force: str | None, which, run, popen_detached) -> tuple[str, str | None]:
    target = _target_of(payload) or "hive"
    if which("wt.exe"):
        prev = _win_fg_get()
        popen_detached(["wt.exe", "-w", "0", "new-tab", "--title", f"hive: {target}",
                        "-d", str(run_dir), "powershell", "-NoProfile",
                        "-ExecutionPolicy", "Bypass", "-File", str(payload)])
        time.sleep(1.5)
        # Windows denies SetForegroundWindow to background processes — the
        # restore is best-effort and can be refused (verified live in the VM)
        if _win_fg_set(prev):
            return (f"Opened a Windows Terminal tab running the dashboard (target {target}); focus restored.", 0)
        return (f"Opened a Windows Terminal tab running the dashboard (target {target}) — "
                "Windows kept focus on the new tab (foreground-lock restriction).", 0)
    try:
        run(["powershell", "-NoProfile", "-Command",
             f"Start-Process powershell -WindowStyle Minimized -ArgumentList "
             f"'-NoProfile','-ExecutionPolicy','Bypass','-File','{payload}'"], timeout=15)
        return ("Opened a minimized PowerShell window running the dashboard "
                "(wt.exe not found; it may briefly take focus).", 0)
    except Exception:
        return (f"MANUAL: & '{payload}'", 1)


# -- driver -------------------------------------------------------------------

def _target_of(payload: Path) -> str | None:
    m = re.search(r"--target (\S+)", payload.read_text(encoding="utf-8", errors="replace"))
    return m.group(1) if m else None


def open_watch(run_dir: Path, os_kind: str, force: str | None, which=shutil.which,
               run=_run, popen_detached=_popen_detached, env: dict | None = None) -> tuple[str, int]:
    """Validate the payload, climb the ladder, return (message, exit_code)."""
    payload = resolve_payload(run_dir, os_kind)
    if payload is None:
        sibling = "watch-tui.sh" if os_kind != "windows" else "watch-tui.ps1"
        return (f"No payload: {run_dir / sibling} is missing — write it first (watch-command section).", 2)
    interp = payload_interpreter(payload)
    if interp is None or not Path(interp).is_file():
        where = interp if interp else "no interpreter path found in it"
        return (f"Payload is stale: {payload} references {where!r}, which does not exist. "
                f"Regenerate the watch scripts, or run by hand: {manual_command(payload, os_kind)}", 2)

    if os_kind == "windows":
        msg, code = _open_windows(payload, run_dir, force, which, run, popen_detached)
    elif os_kind == "macos":
        msg, code = _open_macos(payload, run_dir, force, which, run)
    else:
        msg, code = _open_linux(env=env if env is not None else dict(os.environ),
                                payload=payload, run_dir=run_dir,
                                force=force, which=which, run=run, popen_detached=popen_detached)
    return (msg, code)


def _os_kind() -> str:
    forced = os.environ.get("APIARY_LAUNCH_OS")  # testing valve, like the updater has
    if forced in ("windows", "macos", "wsl", "linux"):
        return forced
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="hive.launch",
        description="Open the hive watch window for a run dir (payload: its watch-tui script).")
    ap.add_argument("run_dir", type=Path, help="the running research directory")
    ap.add_argument("--terminal", default=None, metavar="NAME",
                    help="force a terminal (iterm|terminal on macOS; wt on Windows; "
                         "gnome-terminal, konsole, … on Linux)")
    ap.add_argument("--dry-run", action="store_true", help="print the decision, launch nothing")
    args = ap.parse_args(argv)

    if args.dry_run:
        payload = resolve_payload(args.run_dir, _os_kind())
        if payload is None:
            print("dry run: no payload for this platform; nothing to launch")
            return 2
        print(f"dry run: would validate {payload} and open a watch window for it")
        return 0

    msg, code = open_watch(args.run_dir, _os_kind(), args.terminal)
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())
