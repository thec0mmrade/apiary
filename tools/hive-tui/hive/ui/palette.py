"""Colors lifted from the :root variables of docs/*.html so the TUI matches the explainers."""

INK = "#14120F"
INK2 = "#1C1A16"
PANEL = "#201D18"
LINE = "#332E26"
AMBER = "#F5B301"
AMBER_DIM = "#8A6412"
CREAM = "#F4EFE4"
MUTED = "#9A9183"
TEAL = "#5DCAA5"
CORAL = "#E07B5A"
BLUE = "#6AB8FF"
GREEN = "#7CC48A"
VIOLET = "#C39BFF"

FORAGER_COLORS = [AMBER, TEAL, BLUE, CORAL, VIOLET, GREEN, "#F28FB0", "#E8D36A"]

LOG_STYLES = {
    "phase": AMBER,
    "good": GREEN,
    "bad": CORAL,
    "warn": "#F2C14E",
    "info": CREAM,
}

STATUS_STYLES = {
    "proposed": MUTED,
    "flagged": "#F2C14E",
    "classified": BLUE,
    "proven": GREEN,
    "failed": CORAL,
    "anomaly": VIOLET,
    "parked": AMBER_DIM,
    # claim statuses
    "claimed": MUTED,
    "in-progress": AMBER,
    "resolved": GREEN,
    "refuted": CORAL,
    "contested": VIOLET,
    "deposited": TEAL,
}


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Linear blend from color ``a`` (t=0) to ``b`` (t=1)."""
    t = max(0.0, min(1.0, t))
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return "#{:02X}{:02X}{:02X}".format(round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def forager_color(index: int) -> str:
    return FORAGER_COLORS[index % len(FORAGER_COLORS)]
