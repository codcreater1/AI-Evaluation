"""Draw the README figures: python3 scripts/draw_readme.py

Plain animated SVG in a light and a dark version, without dependencies.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

Theme = dict[str, Any]
Colors = tuple[str, str, str]
Point = Sequence[float]

OUT = Path(__file__).resolve().parents[1] / "docs" / "images"
FONT = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

THEMES: dict[str, Theme] = {
    "light": {
        "sky": ("#cddcfa", "#f3f7ff"),
        "grid": "#b7c9ee",
        "surface": "#ffffff",
        "ink": "#14203a",
        "muted": "#4c5b78",
        "hairline": "#dfe4ec",
        "accent": "#257de0",
        "trace": "#94abd8",
        "tile": ("#ffffff", "#d5dff2", "#bccae6"),
        "off": ("#e6ecf7", "#c9d4e8", "#b3c0d8"),
    },
    "dark": {
        "sky": ("#111a30", "#0d1117"),
        "grid": "#1d2946",
        "surface": "#0d1117",
        "ink": "#f0f4ff",
        "muted": "#a3b1cc",
        "hairline": "#2a2f37",
        "accent": "#338ced",
        "trace": "#3d5a8f",
        "tile": ("#24335a", "#1a2646", "#131d37"),
        "off": ("#33425f", "#27334d", "#1e283f"),
    },
}
# top, front, side
BLUE = ("#7db4f7", "#338ced", "#1f62b0")
NAVY = ("#4a5f8c", "#33466e", "#243353")
WHITE = ("#ffffff", "#f3f6fc", "#c9d3e6")
GREEN = ("#7fe0a0", "#2fb85f", "#1f8a44")
ORANGE = ("#ffb38a", "#f47230", "#bb4f18")
VIOLET = ("#b3a2f7", "#7c5fe8", "#5a40bd")
RED = ("#ffb1ad", "#e5534b", "#b3352e")
PAPER_INK, PAPER_MUTED = "#1b2333", "#5c6880"


class Scene:
    """Boxes in a fixed parallel projection: x runs right, y towards the reader, z up."""

    def __init__(
        self,
        origin: tuple[float, float],
        x: tuple[float, float] = (46, 8),
        y: tuple[float, float] = (-26, 22),
        z: float = 44,
    ) -> None:
        self.origin, self.x, self.y, self.z = origin, x, y, z

    def at(self, x: float, y: float, z: float = 0.0) -> tuple[float, float]:
        ox, oy = self.origin
        return (
            round(ox + x * self.x[0] + y * self.y[0], 1),
            round(oy + x * self.x[1] + y * self.y[1] - z * self.z, 1),
        )

    def face(self, corners: Sequence[Point], fill: str, extra: str = "") -> str:
        points = " ".join("{},{}".format(*self.at(*c)) for c in corners)
        return f'<polygon points="{points}" fill="{fill}"{extra}/>'

    def box(self, x: Point, y: Point, z: Point, colors: Colors) -> str:
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        top, front, side = colors
        return (
            self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top)
            + self.face([(x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (x1, y0, z0)], side)
            + self.face([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], front)
        )

    def write(
        self,
        x: float,
        y: float,
        z: float,
        words: str,
        size: float,
        fill: str,
        weight: int = 400,
        anchor: str = "start",
    ) -> str:
        """Text lying on a front face."""
        px, py = self.at(x, y, z)
        slope = round(self.x[1] / self.x[0], 3)
        return (
            f'<text transform="matrix(1 {slope} 0 1 {px} {py})" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{words}</text>'
        )

    def line(self, points: Sequence[Point], stroke: str, width: float = 2, extra: str = "") -> str:
        path = "M" + "L".join("{} {}".format(*self.at(*p)) for p in points)
        return (
            f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linejoin="round" stroke-linecap="round"{extra}/>'
        )

    def trace(self, points: Sequence[Point], color: str, light: str, delay: float = 0.0) -> str:
        """A line on the floor with a light running along it."""
        pulse = (
            f' class="pulse" style="animation-delay:-{delay}s" pathLength="100" '
            'stroke-dasharray="10 90"'
        )
        return self.line(points, color, 6) + self.line(points, light, 6, pulse)


def label(point: tuple[float, float], name: str, note: str, t: Theme) -> str:
    """Upright text over an object."""
    x, y = point
    return (
        f'<text x="{x}" y="{y}" font-size="22" font-weight="700" fill="{t["ink"]}" '
        f'text-anchor="middle">{name}</text>'
        f'<text x="{x}" y="{y + 22}" font-size="17" fill="{t["muted"]}" '
        f'text-anchor="middle">{note}</text>'
    )


def person(s: Scene, x: float, y: float, colors: Colors) -> str:
    """A figure made of a box and a ball."""
    px, py = s.at(x, y, 2.05)
    return (
        s.box((x - 0.42, x + 0.42), (y - 0.3, y + 0.3), (0, 1.5), colors)
        + f'<circle cx="{px}" cy="{py}" r="19" fill="#f2c6a0"/>'
        f'<path d="M{px - 19} {py}a19 19 0 0 1 38 0q-19 -12 -38 0" fill="#4b3326"/>'
    )


STYLE = (
    ".pulse{animation:pulse 3.2s linear infinite}"
    "@keyframes pulse{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
    ".blink{animation:blink 2.4s ease-in-out infinite alternate}"
    "@keyframes blink{from{opacity:.3}to{opacity:1}}"
    ".hover{animation:hover 3s ease-in-out infinite alternate}"
    "@keyframes hover{from{transform:translateY(3px)}to{transform:translateY(-6px)}}"
)


def svg(width: float, height: int, words: str, body: str, style: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{words}" font-family="{FONT}"><style>{style}'
        "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}"
        f"</style>\n{body}\n</svg>\n"
    )


def stage(t: Theme, s: Scene, height: int, parts: list[str], words: str, style: str = "") -> str:
    """A scene on a grid floor inside a rounded frame."""
    floor = []
    for i in range(-22, 23, 2):
        floor.append(s.line([(i, -13, -0.6), (i, 13, -0.6)], t["grid"], 1))
    for i in range(-13, 14, 2):
        floor.append(s.line([(-22, i, -0.6), (22, i, -0.6)], t["grid"], 1))
    body = [
        '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop stop-color="{t["sky"][0]}"/><stop offset="1" stop-color="{t["sky"][1]}"/>'
        f'</linearGradient><clipPath id="frame"><rect width="1200" height="{height}" rx="18"/>'
        "</clipPath></defs>",
        f'<g clip-path="url(#frame)"><rect width="1200" height="{height}" fill="url(#sky)"/>',
        *floor,
        *parts,
        "</g>",
    ]
    return svg(1200, height, words, "\n".join(body), STYLE + style)


def save(figures: dict[str, Callable[[Theme], str]]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in figures.items():
        for theme, colors in THEMES.items():
            (OUT / f"{name}-{theme}.svg").write_text(draw(colors), encoding="utf-8")


# The run of 2026-12-25 in docs/results.md: one cube per test case, in the order
# of the dataset. The sets hold the positions of the cases that missed a check.
SYSTEMS = [
    ("ATA RAG", "96 of 102 as expected", 17, 6, {57, 71, 82, 87, 91, 101}, (-10.6, -2.1)),
    ("Internship Report Reviewer", "50 of 50 as expected", 10, 5, set[int](), (3.4, -1.75)),
]


def hero(t: Theme) -> str:
    s = Scene((600, 262))
    cube = Scene((0, 0))
    shapes = "".join(
        f'<g id="{name}">{cube.box((0, 0.5), (0, 0.56), (0, 0.44), colors)}</g>'
        for name, colors in (("pass", GREEN), ("miss", RED))
    )
    parts = [f"<defs>{shapes}</defs>"]
    for name, score, columns, rows, missed, (x0, y0) in SYSTEMS:
        x1, y1 = x0 + columns * 0.7, y0 + rows * 0.78
        parts.append(s.box((x0 - 0.4, x1 + 0.2), (y0 - 0.4, y1 + 0.2), (-0.4, 0), t["tile"]))
        for row in range(rows):
            for column in range(columns):
                bad = row * columns + column in missed
                x, y = s.at(x0 + column * 0.7, y0 + row * 0.78, 0.9 if bad else 0.0)
                delay = round((column + row) * 0.16, 2)
                look, shape = ("hover", "miss") if bad else ("wave", "pass")
                parts.append(
                    f'<g class="{look}" style="animation-delay:{delay - 6:.2f}s">'
                    f'<use href="#{shape}" x="{x}" y="{y}"/></g>'
                )
        px, py = s.at((x0 + x1) / 2, y0, 0)
        parts.append(label((px + 10, py - 92), name, score, t))
    style = (
        ".wave{animation:wave 6s ease-in-out infinite}"
        "@keyframes wave{0%,12%,100%{transform:translateY(0)}6%{transform:translateY(-11px)}}"
    )
    words = (
        "One cube per test case. ATA RAG: 96 of 102 as expected, six red cubes stand out. "
        "Internship Report Reviewer: 50 of 50 as expected."
    )
    return stage(t, s, 440, parts, words, style)


def cases(s: Scene, x: float) -> str:
    sheets = [
        s.box((x - 0.9, x + 0.9), (-0.8, 0.8), (i * 0.3, i * 0.3 + 0.2), WHITE) for i in range(5)
    ]
    return "".join(sheets)


def system(s: Scene, x: float) -> str:
    parts = [s.box((x - 0.8, x + 0.8), (-0.75, 0.75), (0, 2.1), NAVY)]
    for i in range(4):
        z = 0.25 + i * 0.45
        lamp = [
            (x - 0.55, 0.75, z),
            (x + 0.1, 0.75, z),
            (x + 0.1, 0.75, z + 0.18),
            (x - 0.55, 0.75, z + 0.18),
        ]
        parts.append(
            s.face(lamp, "#5fe39a", f' class="blink" style="animation-delay:-{i * 0.7:.1f}s"')
        )
    return "".join(parts)


def checks(s: Scene, x: float) -> str:
    parts = []
    for i in range(3):
        left = x - 1.1 + i * 0.8
        parts.append(s.box((left, left + 0.6), (-0.6, 0.6), (0, 1.3), BLUE))
        parts.append(s.write(left + 0.3, 0.6, 0.45, "✓", 22, "#ffffff", 800, "middle"))
    return "".join(parts)


def baseline(s: Scene, x: float) -> str:
    before = s.box((x - 0.9, x - 0.15), (-0.5, 0.5), (0, 1.8), VIOLET)
    return before + s.box((x + 0.15, x + 0.9), (-0.5, 0.5), (0, 1.35), GREEN)


def verdict(s: Scene, x: float) -> str:
    card = s.box((x - 0.95, x + 0.95), (-0.15, 0.15), (0.1, 1.9), RED)
    return f'<g class="hover">{card}{s.write(x, 0.15, 0.72, "✕", 40, "#ffffff", 800, "middle")}</g>'


STEPS = [
    (cases, "Test cases", "versioned JSONL"),
    (system, "Real system", "called over HTTP"),
    (checks, "Evaluators", "plain code first"),
    (baseline, "Comparison", "with the last good run"),
    (verdict, "Check on the PR", "red when it got worse"),
]


def flow(t: Theme) -> str:
    s = Scene((600, 192))
    parts = [s.trace([(-10.5, 0, -0.1), (10.5, 0, -0.1)], t["trace"], "#5fb0ff")]
    for i, (draw, name, note) in enumerate(STEPS):
        x = -9.6 + i * 4.8
        parts.append(s.box((x - 1.5, x + 1.5), (-1.3, 1.3), (-0.3, 0), t["tile"]))
        parts.append(draw(s, x))
        px, py = s.at(x, 0, 0)
        parts.append(label((px, py + 82), name, note, t))
    words = "Five steps. " + " ".join(f"{name}: {note}." for _, name, note in STEPS)
    return stage(t, s, 400, parts, words)


if __name__ == "__main__":
    save({"readme-hero": hero, "readme-flow": flow})
