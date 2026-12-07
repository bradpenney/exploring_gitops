"""Helpers shared by the Exploring Linux figure generators (copied from exploring_computer_science's cs_kit.py).

On top of style3d: monospace text, arrows and curves, lit nodes for trees and
lists, and a small state-machine renderer (states, transitions, self-loops,
start arrows, accepting double rings) plus a simulator so traces printed in a
figure are computed, never typed by hand.
"""

import math

from style3d import AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, shade, text  # noqa: F401

BLUE = "#4299e1"
PURPLE = "#9f7aea"
TEAL = "#38b2ac"
YELLOW = "#d69e2e"
MONO = "JetBrains Mono, Consolas, monospace"


def code(x, y, s, fill=AMBER_LIGHT, size=12, anchor="middle", weight="normal"):
    """Monospace text; xml:space keeps runs of spaces."""
    return text(x, y, s, size, fill, anchor, weight).replace(
        "<text ", f'<text font-family="{MONO}" xml:space="preserve" ', 1)


def arrow(x1, y1, x2, y2, color=AMBER, dash="", wdt=3):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{wdt}"{d} marker-end="url(#arrow)"/>')


def curve(d, color=AMBER, dash="", wdt=3, head=True):
    da = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#arrow)"' if head else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{wdt}"{da}{m}/>'


def card(x, y, w, h, color, fill_op=0.0, rx=10, dash=""):
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{color if fill_op else "#1a202c"}" fill-opacity="{fill_op or 0.85}" '
            f'stroke="{color}" stroke-width="2"{da}/>')


def node(x, y, r, color, label="", size=15, lit=False):
    """A lit sphere-like node (trees, lists, states)."""
    out = []
    if lit:
        out.append(f'<circle cx="{x}" cy="{y}" r="{r * 1.9:.1f}" fill="url(#glow)"/>')
    out.append(f'<ellipse cx="{x}" cy="{y + r + 6:.1f}" rx="{r * 0.9:.1f}" ry="{r * 0.22:.1f}" '
               f'fill="#000" fill-opacity="0.35"/>')
    out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{shade(color, -0.45)}" stroke="{color}" stroke-width="2.5"/>')
    out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#gloss)" fill-opacity="0.8"/>')
    if label:
        out.append(code(x, y + size * 0.36, label, TEXT, size, weight="bold"))
    return out


# ---------------------------------------------------------------- state machines
class FSM:
    """Positions and drawing for one state machine.

    states: {name: (x, y)}. Long names are drawn under the circle.
    """

    def __init__(self, states, r=30, color=BLUE, accepting=(), colors=None, lit=(), size=14, labels=None):
        self.p = states
        self.r = r
        self.color = color
        self.accepting = set(accepting)
        self.colors = colors or {}
        self.lit = set(lit)
        self.size = size
        self.labels = labels or {}

    def _dir(self, a, b):
        (x1, y1), (x2, y2) = a, b
        L = math.hypot(x2 - x1, y2 - y1) or 1
        return (x2 - x1) / L, (y2 - y1) / L

    def states(self, dim=()):
        out = []
        for name, (x, y) in self.p.items():
            col = self.colors.get(name, self.color)
            if name in dim:
                col = "#4a5568"
            if name in self.accepting:
                out.append(f'<circle cx="{x}" cy="{y}" r="{self.r + 7}" fill="none" stroke="{col}" stroke-width="2.5"/>')
            out += node(x, y, self.r, col, lit=name in self.lit)
            lab = self.labels.get(name, name)
            if len(lab) * self.size * 0.62 < self.r * 1.8:
                out.append(code(x, y + self.size * 0.36, lab, TEXT, self.size, weight="bold"))
            else:
                out.append(code(x, y + self.r + 26, lab, TEXT, self.size - 1, weight="bold"))
        return out

    def start(self, name, dx=-75, dy=0, label="start"):
        x, y = self.p[name]
        ux, uy = self._dir((x + dx, y + dy), (x, y))
        ex, ey = x - ux * (self.r + 10), y - uy * (self.r + 10)
        out = [arrow(x + dx, y + dy, ex, ey, MUTED, wdt=2.5)]
        if label:
            out.append(text(x + dx - ux * 6, y + dy - uy * 6 - 8, label, 11, MUTED, italic=True))
        return out

    def edge(self, a, b, label, bend=0.0, color=AMBER, lab_off=None, lab_color=None, size=12, dash="", wdt=3):
        """Quadratic transition a -> b; bend is the control offset in px (sign picks the side)."""
        (x1, y1), (x2, y2) = self.p[a], self.p[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ux, uy = self._dir((x1, y1), (x2, y2))
        nx, ny = -uy, ux
        cx, cy = mx + nx * bend, my + ny * bend
        sx, sy = self._dir((x1, y1), (cx, cy))
        ex, ey = self._dir((x2, y2), (cx, cy))
        p1 = (x1 + sx * (self.r + 3), y1 + sy * (self.r + 3))
        p2 = (x2 + ex * (self.r + 11), y2 + ey * (self.r + 11))
        out = [curve(f"M{p1[0]:.1f},{p1[1]:.1f} Q{cx:.1f},{cy:.1f} {p2[0]:.1f},{p2[1]:.1f}", color, dash, wdt)]
        lx = 0.25 * p1[0] + 0.5 * cx + 0.25 * p2[0]
        ly = 0.25 * p1[1] + 0.5 * cy + 0.25 * p2[1]
        side = 1 if bend >= 0 else -1
        if lab_off is None:  # clear a horizontal text box off the curve, whatever the edge angle
            lab_off = len(label) * size * 0.31 * abs(nx) + size * 0.6 * abs(ny) + 7
        out.append(code(lx + nx * lab_off * side, ly + ny * lab_off * side + 4, label, lab_color or AMBER_LIGHT, size))
        return out

    def loop(self, name, label, angle=-90, color=AMBER, size=12, lab_color=None):
        x, y = self.p[name]
        r = self.r
        t = math.radians(angle)

        def at(deg, dist):
            a = t + math.radians(deg)
            return x + math.cos(a) * dist, y + math.sin(a) * dist
        p1, p2 = at(-28, r + 3), at(28, r + 11)
        c1, c2 = at(-40, r * 2.9), at(40, r * 2.9)
        out = [curve(f"M{p1[0]:.1f},{p1[1]:.1f} C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}",
                     color)]
        lx, ly = at(0, r * 2.3 + 8)
        out.append(code(lx, ly + 4, label, lab_color or AMBER_LIGHT, size))
        return out


def run_dfa(delta, start, s):
    """Return the list of states visited; None marks a missing transition (stuck)."""
    path, q = [start], start
    for ch in s:
        q = delta.get((q, ch))
        path.append(q)
        if q is None:
            break
    return path


def trace_strip(x, y, inputs, path, accept, color=BLUE, cell=58):
    """A row of visited states with the consumed symbol over each arrow; returns parts and width."""
    out = []
    for i, q in enumerate(path):
        cx = x + i * cell * 1.55
        col = RED if q is None else (GREEN if (i == len(path) - 1 and q in accept) else color)
        lab = "stuck" if q is None else q
        out.append(f'<rect x="{cx - cell / 2:.1f}" y="{y - 16}" width="{cell}" height="30" rx="15" '
                   f'fill="{shade(col, -0.55)}" stroke="{col}" stroke-width="2"/>')
        out.append(code(cx, y + 4, lab, TEXT, 11 if len(lab) < 7 else 10, weight="bold"))
        if i < len(path) - 1:
            ax = cx + cell / 2 + 3
            out.append(arrow(ax, y - 1, ax + cell * 0.55 - 8, y - 1, MUTED, wdt=2))
            out.append(code(ax + cell * 0.27, y - 9, inputs[i], AMBER_LIGHT, 12, weight="bold"))
    return out, (len(path) - 1) * cell * 1.55 + cell


def halo(t, bg="#252c39", w=5):
    """Give a text element a background-coloured outline so it reads cleanly over lines."""
    return t.replace("<text ", f'<text paint-order="stroke" stroke="{bg}" stroke-width="{w}" stroke-linejoin="round" ', 1)


def chooser(parts, qx, qy, question, branches, qw=200, tx=560, tw=290, top=95, gap=None, cond_x=None):
    """A decision fan: one question card on the left, one branch per answer.

    branches: [(condition, tool, note, color)]; tool is monospace, note italic.
    """
    from style3d import shade as _sh, MUTED as _M, TEXT as _T
    n = len(branches)
    gap = gap or min(78, (430 - top) / max(n - 1, 1)) if n > 1 else 0
    ys = [top + 30 + i * gap for i in range(n)]
    mid = (ys[0] + ys[-1]) / 2 if qy is None else qy
    parts.append(card(qx, mid - 34, qw, 68, AMBER, 0.15))
    for k, line in enumerate(question.split("\n")):
        parts.append(text(qx + qw / 2, mid - 6 + k * 18 - (len(question.split("\n")) - 1) * 9, line, 13, AMBER_LIGHT,
                          weight="bold"))
    cx = cond_x or (qx + qw + tx) / 2
    for y, (cond, tool, note, col) in zip(ys, branches):
        parts.append(curve(f"M{qx + qw},{mid} C{qx + qw + 60},{mid} {tx - 90},{y} {tx - 8},{y}", col, wdt=2.5))
        parts.append(halo(text(cx + 10, y - 8 + (mid - y) * 0.12, cond, 11, col, italic=True)))
        parts.append(f'<rect x="{tx}" y="{y - 24}" width="{tw}" height="48" rx="10" fill="{_sh(col, -0.6)}" '
                     f'stroke="{col}" stroke-width="2"/>')
        parts.append(code(tx + 14, y - 2, tool, _T, 13, "start", weight="bold"))
        parts.append(text(tx + 14, y + 16, note, 11, _M, "start", italic=True))
    return ys
