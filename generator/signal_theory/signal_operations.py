"""Exercise: transformation, windowing, Dirac sifting and sampling of a signal.

Given a piecewise-linear x(t), sketch
  a) x(a t + b)                        (mirrored and scaled)
  b) x(t) * [u(t - t1) - u(t - t2)]    (cut out by a rectangular window)
  c) x(t) * delta(t - t0)              (sifting: x(t0) delta(t - t0))
  d) x(t / k) * delta(t - t0)
  e) x[n] = x(n Ts)                    (sampling)
Each part is checked through numbers that pin down the sketch.
"""

from __future__ import annotations

import math
import random
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from core import Exercise, Step, new_seed  # noqa: E402
from signal_theory import signal_utils as su  # noqa: E402

EXERCISE_ID = "sig-operations"
TITLE = "Signal Operations: Window, Dirac Impulse, Sampling"


def _tex_step(t0: F) -> str:
    """u(t - t0) in LaTeX."""
    if t0 == 0:
        return "\\mathrm{u}(t)"
    return f"\\mathrm{{u}}({su.tex_arg(F(1), -t0)})"


def _tex_delta(t0: F) -> str:
    if t0 == 0:
        return "\\delta(t)"
    return f"\\delta({su.tex_arg(F(1), -t0)})"


def _dirac_position(x, a: F, rng: random.Random) -> F:
    """A t0 (integer if possible, else on the 0.5 s grid) such that x(a t0)
    is off any jump and has a non-zero, easily typed value."""
    lo, hi = su.support(x)
    jumps = set(su.jumps(x))
    for grid in (F(1), F(1, 2)):
        candidates = []
        t0 = F(math.floor(lo / a)) - 1
        while t0 <= hi / a + 1:
            v = su.value(x, a * t0)
            if t0 != 0 and a * t0 not in jumps and v != 0 and v.denominator in (1, 2, 4):
                candidates.append(t0)
            t0 += grid
        if candidates:
            return rng.choice(candidates)
    raise ValueError("no usable Dirac position")


def _plain_delta(t0: F) -> str:
    if t0 == 0:
        return "δ(t)"
    return f"δ(t {'−' if t0 > 0 else '+'} {su.fmt(abs(t0))} s)"


def generate(seed: int | None = None) -> Exercise:
    rng = random.Random(seed)
    if seed is None:
        seed = new_seed(rng)
        rng = random.Random(seed)

    x = su.random_signal(rng)
    lo, hi = su.support(x)

    # a) mirrored + scaled + shifted
    a_a = F(rng.choice((-2, -1, -1)) if rng.random() < 0.6 else F(-1, 2))
    b_a = F(rng.choice((-1, 1, 2)))
    y_a = su.transform(x, F(1), a_a, b_a)

    # b) window [t1, t2) that actually cuts something off
    windows = [
        (F(t1), F(t2))
        for t1 in range(int(lo), int(hi))
        for t2 in range(t1 + 1, int(hi) + 2)
        if (t1 > lo or t2 < hi) and any(v != 0 for _, v in su.window(x, F(t1), F(t2)))
    ]
    t1, t2 = rng.choice(windows)
    y_b = su.window(x, t1, t2)

    # c), d) Dirac sifting
    t_c = _dirac_position(x, F(1), rng)
    w_c = su.value(x, t_c)
    k = F(rng.choice((2, 2, 3)))
    t_d = _dirac_position(x, 1 / k, rng)
    w_d = su.value(x, t_d / k)

    # e) sampling
    ts = F(rng.choice((1, 2)), 2)
    ns = list(range(math.floor(lo / ts), math.ceil(hi / ts) + 1))
    samples = [(n, su.value(x, n * ts)) for n in ns]
    jump_values = ", ".join(f"$x({su.tex_seconds(t)}) = {su.tex_num(su.value(x, t))}\\,\\mathrm{{V}}$"
                            for t in su.jumps(x))

    tex_a = su.tex_call("x", F(1), a_a, b_a)
    tex_b = f"x(t)\\cdot\\left[{_tex_step(t1)} - {_tex_step(t2)}\\right]"
    tex_c = f"x(t)\\cdot{_tex_delta(t_c)}"
    tex_d = f"x\\left(\\frac{{t}}{{{k}}}\\right)\\cdot{_tex_delta(t_d)}"
    jump_note = f" At the jumps assume {jump_values}." if jump_values else ""
    prompt = (
        "The continuous-time signal $x(t)$ is shown below. Sketch the following signals "
        "($\\mathrm{u}(t)$: continuous-time unit step, $\\delta(t)$: Dirac impulse):\n\n"
        f"a) ${tex_a}$\n"
        f"b) ${tex_b}$\n"
        f"c) ${tex_c}$\n"
        f"d) ${tex_d}$\n"
        f"e) Represent $x(t)$ as a discrete-time signal $x[n]$ with $T_s = {su.tex_seconds(ts)}$.{jump_note}\n\n"
        "To check your sketches: for a) and b) enter where the signal starts/ends and one value; "
        "for the Dirac impulses enter position and weight; for e) every sample."
    )

    ta_check, va_check = su.pick_check_time(y_a, rng)
    tb_check, vb_check = su.pick_check_time(y_b, rng)
    lo_a, hi_a = su.support(y_a)
    lo_b, hi_b = su.support(y_b)

    steps = [
        Step(
            f"**a)** ${tex_a}$\n\n{su.explain_transform(F(1), a_a, b_a, x)}\n\n"
            f"Non-zero only on $[{su.tex_num(lo_a)}, {su.tex_num(hi_a)}]$ s.",
            diagram=su.plot_svg(y_a, ghost=x, ylabel="x_a(t) in V"),
        ),
        Step(
            f"**b)** ${tex_b}$\n\n$\\mathrm{{u}}(t - t_1) - \\mathrm{{u}}(t - t_2)$ is a rectangular "
            f"window that is 1 for ${su.tex_num(t1)}\\,\\mathrm{{s}} \\le t < {su.tex_num(t2)}\\,\\mathrm{{s}}$ "
            "and 0 elsewhere. Multiplying keeps $x(t)$ inside the window and sets everything outside to 0 "
            "(jumps can appear at the window edges).",
            diagram=su.plot_svg(y_b, ghost=x, ylabel="x_b(t) in V"),
        ),
        Step(
            f"**c)** ${tex_c}$\n\nSifting property: $x(t)\\,\\delta(t - t_0) = x(t_0)\\,\\delta(t - t_0)$. "
            f"With $t_0 = {su.tex_seconds(t_c)}$: $x({su.tex_seconds(t_c)}) = {su.tex_num(w_c)}$, so the result is "
            f"${su.tex_num(w_c)}\\,\\mathrm{{V}}\\cdot{_tex_delta(t_c)}$ -- a single Dirac impulse at "
            f"$t = {su.tex_seconds(t_c)}$ with weight ${su.tex_num(w_c)}$.",
            diagram=su.plot_svg(diracs=[(t_c, w_c)], ylabel="x_c(t)"),
        ),
        Step(
            f"**d)** ${tex_d}$\n\nThe Dirac impulse sits at $t_0 = {su.tex_seconds(t_d)}$, so evaluate the "
            f"*scaled* signal there: $x\\left(\\frac{{{su.tex_num(t_d)}\\,\\mathrm{{s}}}}{{{k}}}\\right) = "
            f"x({su.tex_seconds(t_d / k)}) = {su.tex_num(w_d)}$. Result: "
            f"${su.tex_num(w_d)}\\,\\mathrm{{V}}\\cdot{_tex_delta(t_d)}$. (Common mistake: evaluating "
            f"$x$ at ${su.tex_seconds(t_d)}$ instead.)",
            diagram=su.plot_svg(diracs=[(t_d, w_d)], ylabel="x_d(t)"),
        ),
        Step(
            f"**e)** $x[n] = x(n T_s)$ with $T_s = {su.tex_seconds(ts)}$, i.e. sample at "
            f"$t = {', '.join(su.tex_num(n * ts) for n in ns)}$ s:\n\n"
            + ", ".join(f"$x[{n}] = {su.tex_num(v)}$" for n, v in samples)
            + "\n\nAll other samples are 0.",
            diagram=su.plot_svg(stems=[(F(n), v) for n, v in samples], ylabel="x[n] in V", xlabel="n"),
        ),
    ]

    rows = [
        {"label": f"a) value at $t = {su.tex_seconds(ta_check)}$",
         "cells": [float(lo_a), float(hi_a), float(va_check)]},
        {"label": f"b) value at $t = {su.tex_seconds(tb_check)}$",
         "cells": [float(lo_b), float(hi_b), float(vb_check)]},
        {"label": "c) Dirac: position, —, weight", "cells": [float(t_c), None, float(w_c)]},
        {"label": "d) Dirac: position, —, weight", "cells": [float(t_d), None, float(w_d)]},
    ]

    final_answer = "\n".join(
        [
            f"a) non-zero on [{su.fmt(lo_a)}, {su.fmt(hi_a)}] s",
            f"b) non-zero on [{su.fmt(lo_b)}, {su.fmt(hi_b)}] s",
            f"c) {su.fmt(w_c)} V · {_plain_delta(t_c)}",
            f"d) {su.fmt(w_d)} V · {_plain_delta(t_d)}",
            "e) " + ", ".join(f"x[{n}] = {su.fmt(v)}" for n, v in samples),
        ]
    )

    return Exercise(
        id=EXERCISE_ID,
        seed=seed,
        title=TITLE,
        prompt=prompt,
        steps=steps,
        answers={
            "x": [[str(t), str(v)] for t, v in x],
            "samples": {str(n): str(v) for n, v in samples},
        },
        diagram=su.plot_svg(x),
        final_answer=final_answer,
        check_table={
            "col_headers": ["starts at / position (s)", "ends at (s)", "value / weight (V)"],
            "rows": rows,
            "cell_hint": "The signal is 0 outside [start, end].",
        },
        check_answers=[
            {"label": f"e) x[{n}]", "value": float(v), "type": "number", "unit": "V"}
            for n, v in samples
        ],
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate a signal operations exercise.")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    ex = generate(args.seed)
    if args.json:
        print(ex.to_json(indent=2))
    else:
        print(f"[seed={ex.seed}] {ex.title}\n")
        print(ex.prompt)
        print("\n--- Solution ---")
        for i, step in enumerate(ex.steps, 1):
            print(f"{i}. {step.text}")
        print("\nFinal answer:", ex.final_answer)
