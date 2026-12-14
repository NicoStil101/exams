"""Shared helpers for the signal-theory sketching exercises.

A continuous-time signal is a piecewise-linear list of points (t, v) with
non-decreasing t, starting and ending at value 0; two consecutive points
with the same t encode a jump. Outside [first t, last t] the signal is 0.
All coordinates are Fractions, so every transformation stays exact.
"""

from __future__ import annotations

import random
from fractions import Fraction as F

Points = list[tuple[F, F]]


# ---------------------------------------------------------------- formatting

def fmt(x: F) -> str:
    """Plain number: integer, short decimal, or p/q."""
    x = F(x)
    if x.denominator == 1:
        return str(x.numerator)
    d = x.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if d == 1:
        return f"{float(x):g}"
    return f"{x.numerator}/{x.denominator}"


def tex_num(x: F) -> str:
    x = F(x)
    s = fmt(x)
    if "/" in s:
        sign = "-" if x < 0 else ""
        return f"{sign}\\tfrac{{{abs(x.numerator)}}}{{{x.denominator}}}"
    return s


def tex_seconds(x: F) -> str:
    return f"{tex_num(x)}\\,\\mathrm{{s}}"


def tex_arg(a: F, b: F) -> str:
    """LaTeX for the time argument a*t + b (b in seconds)."""
    a, b = F(a), F(b)
    sign = "-" if a < 0 else ""
    m = abs(a)
    if m == 1:
        term = "t"
    elif m.denominator == 1:
        term = f"{m.numerator}t"
    elif m.numerator == 1:
        term = f"\\frac{{t}}{{{m.denominator}}}"
    else:
        term = f"\\frac{{{m.numerator}t}}{{{m.denominator}}}"
    out = sign + term
    if b > 0:
        out += f" + {tex_seconds(b)}"
    elif b < 0:
        out += f" - {tex_seconds(-b)}"
    return out


def tex_call(name: str, amp: F, a: F, b: F) -> str:
    """e.g. -2x(-2t - 2 s)."""
    amp = F(amp)
    if amp == 1:
        coef = ""
    elif amp == -1:
        coef = "-"
    else:
        coef = tex_num(amp) + "\\,"
    arg = tex_arg(a, b)
    if "frac" in arg:
        return f"{coef}{name}\\left({arg}\\right)"
    return f"{coef}{name}({arg})"


# ---------------------------------------------------------------- evaluation

def limits(points: Points, t: F) -> tuple[F, F]:
    """(left limit, right limit) of the signal at t."""
    t = F(t)
    if t < points[0][0] or t > points[-1][0]:
        return F(0), F(0)
    same = [v for pt, v in points if pt == t]
    if same:
        return same[0], same[-1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t0 < t < t1:
            v = v0 + (v1 - v0) * (t - t0) / (t1 - t0)
            return v, v
    return F(0), F(0)


def value(points: Points, t: F) -> F:
    """Signal value; at a jump the side with the larger magnitude is taken."""
    left, right = limits(points, t)
    return left if abs(left) >= abs(right) else right


def jumps(points: Points) -> list[F]:
    out = []
    for t in breakpoints(points):
        left, right = limits(points, t)
        if left != right:
            out.append(t)
    return out


def breakpoints(points: Points) -> list[F]:
    return sorted({t for t, _ in points})


def support(points: Points) -> tuple[F, F]:
    """Smallest interval outside of which the signal is 0."""
    nz = [i for i, (_, v) in enumerate(points) if v != 0]
    return points[nz[0] - 1][0], points[nz[-1] + 1][0]


def simplify(points: Points) -> Points:
    out: Points = []
    for p in points:
        if out and out[-1] == p:
            continue
        if len(out) >= 2 and out[-2][0] == out[-1][0] == p[0]:
            out.pop()  # keep only the outer values of a jump
        out.append(p)
    return out


# ---------------------------------------------------------------- operations

def transform(points: Points, amp: F, a: F, b: F) -> Points:
    """Points of y(t) = amp * x(a*t + b): breakpoint tau moves to (tau - b)/a."""
    out = [((t - b) / a, amp * v) for t, v in points]
    if a < 0:
        out.reverse()
    return out


def window(points: Points, t1: F, t2: F) -> Points:
    """x(t) * [u(t - t1) - u(t - t2)]."""
    _, r1 = limits(points, t1)
    l2, _ = limits(points, t2)
    inner = [p for p in points if t1 < p[0] < t2]
    return simplify([(F(t1), F(0)), (F(t1), r1), *inner, (F(t2), l2), (F(t2), F(0))])


def pick_check_time(points: Points, rng: random.Random) -> tuple[F, F]:
    """A time on the 1/4 grid strictly inside a segment with a non-zero,
    easily typed value -- used for the self-check inputs."""
    lo, hi = support(points)
    bps = set(breakpoints(points))
    candidates = []
    t = lo
    while t <= hi:
        v = value(points, t)
        if t not in bps and v != 0 and v.denominator in (1, 2, 4, 8):
            candidates.append((t, v))
        t += F(1, 4)
    return rng.choice(candidates)


def explain_transform(amp: F, a: F, b: F, points: Points) -> str:
    """Worked-solution text for y(t) = amp * x(a*t + b)."""
    ops = []
    if abs(a) != 1:
        kind = "stretch" if abs(a) < 1 else "compress"
        ops.append(f"{kind} the time axis by a factor of ${tex_num(1 / abs(a))}$")
    if a < 0:
        ops.append("mirror about $t = 0$")
    shift = -b / a
    if shift:
        ops.append(f"shift by ${tex_seconds(abs(shift))}$ to the {'right' if shift > 0 else 'left'}")
    if amp != 1:
        ops.append(f"multiply the amplitude by ${tex_num(amp)}$")
    mapping = ", ".join(
        f"${tex_num(t)} \\mapsto {tex_num((t - b) / a)}$" for t in breakpoints(points)
    )
    rewritten = ""
    if b and a != 1:
        sign = "+" if b / a >= 0 else "-"
        rewritten = f"x\\left({tex_num(a)}\\,(t {sign} {tex_seconds(abs(b / a))})\\right)"
    order = "; ".join(f"({i}) {op}" for i, op in enumerate(ops, 1))
    text = (
        f"Each corner point $\\tau$ of $x$ appears where $a t + b = \\tau$, i.e. at "
        f"$t = (\\tau - b)/a$ with $a = {tex_num(a)}$, $b = {tex_seconds(b)}$."
    )
    if rewritten:
        text += f" Factor out $a$: $x({tex_arg(a, b)}) = {rewritten}$."
    text += f"\n\nSteps: {order}.\n\nCorner points (s): {mapping}."
    return text


# ---------------------------------------------------------------- generation

_BLOCKS = ("rect", "triangle", "rect_ramp", "ramp_up", "ramp_down")


def _block(kind: str, s: int, w: int, amp: int) -> Points:
    s, amp = F(s), F(amp)
    if kind == "rect":
        return [(s, F(0)), (s, amp), (s + w, amp), (s + w, F(0))]
    if kind == "triangle":
        return [(s, F(0)), (s + F(w, 2), amp), (s + w, F(0))]
    if kind == "rect_ramp":
        return [(s, F(0)), (s, amp), (s + 1, amp), (s + w, F(0))]
    if kind == "ramp_up":
        return [(s, F(0)), (s + w, amp), (s + w, F(0))]
    return [(s, F(0)), (s, amp), (s + w, F(0))]


def random_signal(rng: random.Random) -> Points:
    """Two simple shapes (rectangle, triangle, ramps, ...) on the integer grid,
    side by side, spanning 3-4 s and placed around t = 0."""
    kinds = rng.sample(_BLOCKS, 2)
    widths = []
    for kind in kinds:
        if kind == "triangle":
            widths.append(2)
        elif kind == "rect_ramp":
            widths.append(2)
        else:
            widths.append(rng.choice((1, 2)))
    gap = rng.choice((0, 0, 1)) if sum(widths) < 4 else 0
    start = rng.choice((-2, -1, 0))
    amps = [1, rng.choice((1, 1, 2))]
    rng.shuffle(amps)
    pts: Points = []
    s = start
    for kind, w, amp in zip(kinds, widths, amps):
        pts += _block(kind, s, w, amp)
        s += w + gap
    return simplify(pts)


# ---------------------------------------------------------------- plotting

_W, _H = 460, 200
_ML, _MR, _MT, _MB = 30, 64, 30, 30


def plot_svg(
    points: Points | None = None,
    *,
    ghost: Points | None = None,
    diracs: list[tuple[F, F]] = (),
    stems: list[tuple[F, F]] = (),
    ylabel: str = "x(t) in V",
    xlabel: str = "t in s",
) -> str:
    """Axes plus any of: a piecewise-linear curve, a dashed reference curve
    (`ghost`), Dirac arrows (position, weight) and discrete stems."""
    ts: list[F] = [F(0)]
    vs: list[F] = [F(0), F(1)]
    for pts in (points, ghost):
        if pts:
            ts += [t for t, _ in pts]
            vs += [v for _, v in pts]
    for t, v in [*diracs, *stems]:
        ts.append(t)
        vs.append(v)
    tmin, tmax = min(float(min(ts)) - 0.7, -1.5), max(float(max(ts)) + 0.7, 2.5)
    vmin, vmax = float(min(vs)), float(max(vs))
    vpad = 0.25 * (vmax - vmin)
    vmin, vmax = vmin - (vpad if vmin < 0 else 0.15), vmax + vpad

    sx = (_W - _ML - _MR) / (tmax - tmin)
    sy = (_H - _MT - _MB) / (vmax - vmin)

    def X(t) -> float:
        return round(_ML + (float(t) - tmin) * sx, 2)

    def Y(v) -> float:
        return round(_MT + (vmax - float(v)) * sy, 2)

    ink = "var(--diagram-ink, #111)"
    muted = "var(--diagram-muted, #888)"
    x0, y0 = X(0), Y(0)
    parts = [
        f'<svg viewBox="0 0 {_W} {_H}" width="{_W}" height="{_H}" xmlns="http://www.w3.org/2000/svg" '
        f'class="signal-diagram" style="max-width:100%;height:auto">',
        "<style>.signal-diagram text { font-family: Georgia, 'Times New Roman', serif; font-size: 13px; "
        f"fill: {ink}; }}</style>",
        # axes with arrow heads
        f'<line x1="{_ML - 10}" y1="{y0}" x2="{_W - _MR + 12}" y2="{y0}" stroke="{ink}" stroke-width="1.3"/>',
        f'<polygon points="{_W - _MR + 20},{y0} {_W - _MR + 10},{y0 - 4} {_W - _MR + 10},{y0 + 4}" fill="{ink}"/>',
        f'<line x1="{x0}" y1="{_H - _MB + 14}" x2="{x0}" y2="{_MT - 12}" stroke="{ink}" stroke-width="1.3"/>',
        f'<polygon points="{x0},{_MT - 20} {x0 - 4},{_MT - 10} {x0 + 4},{_MT - 10}" fill="{ink}"/>',
        f'<text x="{_W - _MR + 24}" y="{y0 + 18}">{xlabel}</text>',
        f'<text x="{x0 + 10}" y="{_MT - 8}">{ylabel}</text>',
    ]
    step = 1 if tmax - tmin <= 14 else 2
    for k in range(int(tmin) - 1, int(tmax) + 2):
        if not tmin <= k <= tmax:
            continue
        if step == 1 and tmax - tmin <= 9 and tmin <= k + 0.5 <= tmax:
            parts.append(f'<line x1="{X(k + 0.5)}" y1="{y0 - 2.5}" x2="{X(k + 0.5)}" y2="{y0 + 2.5}" '
                         f'stroke="{ink}" stroke-width="1"/>')
        if k == 0 or k % step:
            continue
        parts.append(f'<line x1="{X(k)}" y1="{y0 - 5}" x2="{X(k)}" y2="{y0 + 5}" stroke="{ink}" stroke-width="1.2"/>')
        parts.append(f'<text x="{X(k)}" y="{y0 + 20}" text-anchor="middle">{k}</text>')
    levels = {v for v in vs[2:] if v != 0} | {F(1)}
    if not diracs:
        for v in sorted(levels):
            parts.append(f'<line x1="{x0 - 5}" y1="{Y(v)}" x2="{x0 + 5}" y2="{Y(v)}" stroke="{ink}" stroke-width="1.2"/>')
            parts.append(f'<text x="{x0 - 8}" y="{Y(v) + 4}" text-anchor="end">{fmt(v)}</text>')

    if ghost:
        coords = " L ".join(f"{X(t)},{Y(v)}" for t, v in ghost)
        parts.append(f'<path d="M {coords}" fill="none" stroke="{muted}" stroke-width="1.4" '
                     f'stroke-dasharray="5 4"/>')
    if points:
        coords = " L ".join(f"{X(t)},{Y(v)}" for t, v in points)
        parts.append(f'<path d="M {coords}" fill="none" stroke="{ink}" stroke-width="2.4" '
                     f'stroke-linejoin="round"/>')
    for t, w in diracs:
        tip = Y(w)
        d = -1 if w > 0 else 1
        parts.append(f'<line x1="{X(t)}" y1="{y0}" x2="{X(t)}" y2="{tip - d * 8}" stroke="{ink}" stroke-width="2.4"/>')
        parts.append(f'<polygon points="{X(t)},{tip} {X(t) - 5},{tip - d * 10} {X(t) + 5},{tip - d * 10}" fill="{ink}"/>')
        parts.append(f'<text x="{X(t) + 8}" y="{tip + 4}">({fmt(w)})</text>')
    for t, v in stems:
        parts.append(f'<line x1="{X(t)}" y1="{y0}" x2="{X(t)}" y2="{Y(v)}" stroke="{ink}" stroke-width="2"/>')
        parts.append(f'<circle cx="{X(t)}" cy="{Y(v)}" r="3.6" fill="{ink}"/>')
    parts.append("</svg>")
    return "".join(parts)
