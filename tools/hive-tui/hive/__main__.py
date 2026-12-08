"""CLI entry point: ``python -m hive`` / ``hive``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_COMMONS = Path(__file__).resolve().parents[3] / "commons"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="hive",
        description="Live, interactive dashboard for apiary research runs.",
        epilog="Keys: 1-5 views · space pause · +/- speed · [ ] scrub · home/end · f status filter · "
               "/ search · < > resize journal · r reload commons · ctrl+p command palette · q quit",
    )
    ap.add_argument("run_dir", nargs="?", type=Path,
                    help="run directory (journal.md, hypotheses.md, evidence-log.md, findings.md, events*.jsonl)")
    ap.add_argument("--replay", action="store_true", help="replay the run instead of watching it live")
    ap.add_argument("--speed", type=float, default=None, help="replay speed multiplier (default 1, demo 4)")
    ap.add_argument("--demo", action="store_true", help="replay a bundled synthetic fan-out campaign")
    ap.add_argument("--commons", type=Path, default=None,
                    help=f"commons directory for the Commons view (default: {REPO_COMMONS} if present)")
    ap.add_argument("--target", default=None,
                    help="commons target of this run; pulls its claims.md leases and matching deposits in as foragers")
    args = ap.parse_args(argv)

    from .snapshot import load_run
    from .sources import LiveSource, ReplaySource
    from .ui.app import HiveApp

    commons = args.commons or (REPO_COMMONS if REPO_COMMONS.is_dir() else None)

    if args.demo:
        from . import demo
        app = HiveApp(replay=ReplaySource(demo.build(), speed=args.speed or 4.0), commons=commons,
                      label="synthetic demo")
    elif args.run_dir is None:
        ap.error("give a run directory, or --demo")
    elif not args.run_dir.exists():
        ap.error(f"no such run directory: {args.run_dir}")
    elif args.replay:
        events = load_run(args.run_dir, commons, args.target)
        if not events:
            ap.error(f"nothing to replay in {args.run_dir}")
        app = HiveApp(replay=ReplaySource(events, speed=args.speed or 1.0), commons=commons,
                      label=str(args.run_dir))
    else:
        app = HiveApp(live=LiveSource(args.run_dir, commons, args.target), commons=commons,
                      label=str(args.run_dir))
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
