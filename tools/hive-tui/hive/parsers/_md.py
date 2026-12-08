"""Small, tolerant markdown helpers shared by the parsers."""

from __future__ import annotations

import re

_FENCE = re.compile(r"^\s*(```|~~~)")
_SEP_CELL = re.compile(r"^:?-{2,}:?$")


def strip_fences(text: str) -> str:
    """Drop fenced code blocks (template examples, raw evidence) entirely."""
    out, in_fence = [], False
    for line in text.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def split_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    # Respect escaped pipes and pipes inside backticks.
    cells, buf, in_tick = [], [], False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "`":
            in_tick = not in_tick
        if ch == "|" and not in_tick:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    """All pipe tables in ``text`` as (header, rows)."""
    lines = text.splitlines()
    found, i = [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and lines[i + 1].lstrip().startswith("|"):
            sep = split_row(lines[i + 1])
            if sep and all(_SEP_CELL.match(c.replace(" ", "")) for c in sep if c):
                header = split_row(lines[i])
                rows, j = [], i + 2
                while j < len(lines) and lines[j].lstrip().startswith("|"):
                    rows.append(split_row(lines[j]))
                    j += 1
                found.append((header, rows))
                i = j
                continue
        i += 1
    return found


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def sections(text: str, level: int = 2) -> list[tuple[str, str]]:
    """Split on headings of exactly ``level`` hashes → [(title, body)]. Preamble has title ''."""
    marker = re.compile(r"^#{%d}\s+(.*?)\s*#*\s*$" % level)
    out: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        m = marker.match(line)
        if m and not line.startswith("#" * (level + 1)):
            out.append((m.group(1), []))
        else:
            out[-1][1].append(line)
    return [(t, "\n".join(b)) for t, b in out]


def bullets(body: str) -> list[str]:
    """Top-level ``- `` bullets, folding indented continuation lines into their bullet."""
    items: list[str] = []
    open_item = False
    for line in body.splitlines():
        if re.match(r"^[-*]\s+", line):
            items.append(re.sub(r"^[-*]\s+", "", line).strip())
            open_item = True
        elif open_item and line.startswith((" ", "\t")) and line.strip():
            items[-1] += " " + line.strip()
        elif line.strip():
            open_item = False  # paragraph text closes the current bullet
    return items


def _col(cols: list[str], *names: str) -> int | None:
    """Tolerant table-column lookup: exact normalized name first, then prefix."""
    for n in names:
        if n in cols:
            return cols.index(n)
    for i, c in enumerate(cols):
        if any(c.startswith(n) for n in names):
            return i
    return None


def plain(s: str) -> str:
    """Strip common inline markdown (bold, code ticks, links) for display."""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return s.strip()


def field_lines(body: str) -> dict[str, str]:
    """``- **Name**: value`` lines → {normalized name: value}."""
    out: dict[str, str] = {}
    for line in body.splitlines():
        m = re.match(r"^\s*[-*]?\s*\*\*(.+?)\*\*\s*:?\s*(.*)$", line)
        if m:
            key = norm(m.group(1).rstrip(":"))
            val = m.group(2).lstrip(":").strip()
            if key and key not in out:
                out[key] = val
    return out


DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
