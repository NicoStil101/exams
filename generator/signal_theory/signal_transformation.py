"""Exercise: sketch time-shifted, scaled and mirrored versions of a signal.

Given a piecewise-linear x(t), sketch x_i(t) = A * x(a t + b) for six
combinations of shift, time scaling, time reversal and amplitude scaling.
Sketches can't be graded, so every part asks for checkable features of the
result instead: where it starts and ends, and its value at one time.
"""

from __future__ import annotations

import random
import sys
from fractions import Fraction as F
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from core import Exercise, Step, new_seed  # noqa: E402
from signal_theory import signal_utils as su  # noqa: E402

EXERCISE_ID = "sig-time-transform"
TITLE = "Signal Transformations: Shift, Scale, Mirror"


def _parts(rng: random.Random) -> list[tuple[F, F, F]]:
    """(amp, a, b) for x_i(t) = amp * x(a t + b), easy to hard."""
    k = F(rng.choice((2, 3)))
    return [
        (F(1), F(1), F(rng.choice((1, 2, 3)))),
        (F(1), F(1), F(-rng.choice((1, 2)))),
        (F(1), 1 / k, F(0)),
        (F(1), F(2), F(-rng.choice((1, 2, 3)))),
        (F(1), F(-1, 2), F(rng.choice((-1, 1, 2)))),
        (F(rng.choice((-2, -1, 2))), F(-2), F(-rng.choice((1, 2)))),
    ]


def generate(seed: int | None = None) -> Exercise:
    rng = random.Random(seed)
    if seed is None:
        seed = new_seed(rng)
        rng = random.Random(seed)

    x = su.random_signal(rng)
    parts = _parts(rng)
    letters = "abcdef"

    lines = [
        f"{letter}) $x_{i}(t) = {su.tex_call('x', amp, a, b)}$"
        for i, (letter, (amp, a, b)) in enumerate(zip(letters, parts), 1)
    ]
    prompt = (
        "The continuous-time signal $x(t)$ (in volts) is shown below. "
        "Sketch the following signals $x_i(t)$:\n\n" + "\n".join(lines) + "\n\n"
        "To check your sketch, enter for each signal the interval outside of which it is 0, "
        "and its value at the given time."
    )

    steps = [
        Step(
            "General recipe for $A\\,x(at+b)$: rewrite as $A\\,x\\left(a\\,(t + b/a)\\right)$. "
            "Scale the time axis by $1/|a|$ (mirror if $a<0$), then shift by $-b/a$, then scale "
            "the amplitude by $A$. Equivalently, map every corner point $\\tau$ of $x$ to "
            "$t = (\\tau - b)/a$ and connect the dots."
        )
    ]
    rows = []
    answer_lines = []
    for i, (letter, (amp, a, b)) in enumerate(zip(letters, parts), 1):
        y = su.transform(x, amp, a, b)
        lo, hi = su.support(y)
        t_check, v_check = su.pick_check_time(y, rng)
        name = f"x_{i}(t) = {su.tex_call('x', amp, a, b)}"
        steps.append(
            Step(
                f"**{letter})** ${name}$\n\n{su.explain_transform(amp, a, b, x)}\n\n"
                f"Non-zero only on $[{su.tex_num(lo)}, {su.tex_num(hi)}]$ s; "
                f"$x_{i}({su.tex_seconds(t_check)}) = {su.tex_num(v_check)}$ V.",
                diagram=su.plot_svg(y, ghost=x, ylabel=f"x{i}(t) in V"),
            )
        )
        rows.append(
            {
                "label": f"{letter}) $x_{i}$, value at $t = {su.tex_seconds(t_check)}$",
                "cells": [float(lo), float(hi), float(v_check)],
            }
        )
        answer_lines.append(f"{letter}) [{su.fmt(lo)}, {su.fmt(hi)}] s, x_{i}({su.fmt(t_check)} s) = {su.fmt(v_check)} V")

    return Exercise(
        id=EXERCISE_ID,
        seed=seed,
        title=TITLE,
        prompt=prompt,
        steps=steps,
        answers={
            "x": [[str(t), str(v)] for t, v in x],
            "parts": [[str(amp), str(a), str(b)] for amp, a, b in parts],
        },
        diagram=su.plot_svg(x),
        final_answer="\n".join(answer_lines),
        check_table={
            "col_headers": ["starts at (s)", "ends at (s)", "value (V)"],
            "rows": rows,
            "cell_hint": "The signal is 0 outside [start, end]. The dashed line in the solution is the original x(t).",
        },
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate a signal transformation exercise.")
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
