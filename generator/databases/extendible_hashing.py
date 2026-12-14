"""Exercise: extendible hashing (erweiterbares Hashing).

Keys are hashed with the *inverse binary representation* (least significant
bit first, as in the lecture). The first `d` bits of that string (d = global
depth) select the directory entry. The directory starts with global depth 0
and a single empty bucket. When a full bucket overflows it is split; if its
local depth equals the global depth the directory is doubled first.

Every diagram and step is the direct output of simulating the real algorithm.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from core import Exercise, Step, new_seed  # noqa: E402

EXERCISE_ID = "db-extendible-hashing"
TITLE = "Erweiterbares Hashing: Einfügen in Hashtabelle"

NAMES = [
    "Müller", "Schmidt", "Fischer", "Huber", "Bauer", "Schneider", "Wagner",
    "Weber", "Meyer", "Becker", "Hoffmann", "Koch", "Richter", "Klein", "Wolf",
]


class Bucket:
    def __init__(self, depth: int):
        self.depth = depth
        self.keys: list[int] = []


def rev_bits(k: int, width: int) -> str:
    """Inverse binary representation, padded to `width` bits (LSB first)."""
    return format(k, f"0{width}b")[::-1]


def dir_label(idx: int, d: int) -> str:
    return format(idx, f"0{d}b")[::-1] if d else "ε"


def insert(directory: list[Bucket], d: int, key: int, cap: int):
    """Insert key; returns (directory, global_depth, events)."""
    events: list[str] = []
    while True:
        b = directory[key % (2**d)]
        if len(b.keys) < cap:
            b.keys.append(key)
            return directory, d, events
        # overflow -> split
        if b.depth == d:
            directory = directory + directory
            d += 1
            events.append(f"Verzeichnis verdoppelt (globale Tiefe $d={d}$)")
        b.depth += 1
        nb = Bucket(b.depth)
        bit = b.depth - 1
        old = b.keys
        b.keys, nb.keys = [], []
        for k in old:
            (nb if (k >> bit) & 1 else b).keys.append(k)
        for i in range(len(directory)):
            if directory[i] is b and (i >> bit) & 1:
                directory[i] = nb
        events.append(
            f"Bucket gesplittet (lokale Tiefe jetzt ${b.depth}$)"
        )


def _simulate(keys: list[int], cap: int):
    directory = [Bucket(0)]
    d = 0
    snaps = []
    for k in keys:
        directory, d, events = insert(directory, d, k, cap)
        snaps.append((k, d, _snapshot(directory), events))
    return directory, d, snaps


def _snapshot(directory: list[Bucket]):
    order: list[Bucket] = []
    for b in directory:
        if b not in order:
            order.append(b)
    return [[order.index(b) for b in directory], [(b.depth, sorted(b.keys)) for b in order]]


def _svg(snapshot, d: int, cap: int, width: int, highlight: int | None = None) -> str:
    dir_idx, buckets = snapshot
    rows = len(dir_idx)
    row_h, cell_w = 26, 34
    bucket_h = row_h
    # vertical placement of buckets: centred on mean of their directory rows
    ys = []
    for bi in range(len(buckets)):
        rs = [i for i, x in enumerate(dir_idx) if x == bi]
        ys.append(sum(rs) / len(rs) * row_h)
    for bi in range(1, len(ys)):  # avoid overlap
        order = sorted(range(len(ys)), key=lambda i: ys[i])
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    for a, b in zip(order, order[1:]):
        if ys[b] < ys[a] + bucket_h + 8:
            ys[b] = ys[a] + bucket_h + 8
    H = max(rows * row_h, max(ys) + bucket_h) + 24
    dx, bx = 20, 190
    W = bx + cap * cell_w + 90
    p = [
        f'<svg class="eh-diagram" viewBox="0 0 {W} {H:.0f}" width="{W}" xmlns="http://www.w3.org/2000/svg" '
        'role="img" aria-label="Extendible hashing directory and buckets">',
        "<style>.eh-diagram text{font-family:Georgia,'Times New Roman',serif;font-size:12px;"
        "fill:var(--diagram-ink,#111)}.eh-diagram .m{fill:var(--diagram-muted,#666);font-size:11px}</style>",
        f'<text x="{dx}" y="12" class="m">Verzeichnis (d={d})</text>',
    ]
    top = 20
    for i, bi in enumerate(dir_idx):
        y = top + i * row_h
        p.append(f'<rect x="{dx}" y="{y}" width="110" height="{row_h}" fill="none" stroke="var(--diagram-ink,#111)"/>')
        p.append(f'<text x="{dx + 8}" y="{y + 17}">{dir_label(i, d)}</text>')
        by = top + ys[bi]
        x1, y1 = dx + 110, y + row_h / 2
        x2, y2 = bx, by + bucket_h / 2
        mid = (x1 + x2) / 2
        p.append(
            f'<path d="M{x1},{y1} C{mid},{y1} {mid},{y2} {x2},{y2}" fill="none" '
            'stroke="var(--diagram-line-muted,#999)" stroke-width="1"/>'
        )
    for bi, (depth, ks) in enumerate(buckets):
        y = top + ys[bi]
        for c in range(cap):
            x = bx + c * cell_w
            hl = highlight is not None and c < len(ks) and ks[c] == highlight
            p.append(
                f'<rect x="{x}" y="{y}" width="{cell_w}" height="{bucket_h}" '
                f'fill="{"var(--diagram-hl,#ffe9a8)" if hl else "none"}" stroke="var(--diagram-ink,#111)"/>'
            )
            if c < len(ks):
                p.append(f'<text x="{x + cell_w / 2}" y="{y + 17}" text-anchor="middle">{ks[c]}</text>')
        p.append(f'<text x="{bx + cap * cell_w + 8}" y="{y + 17}" class="m">t={depth}</text>')
    p.append("</svg>")
    return "".join(p)


def generate(seed: int | None = None) -> Exercise:
    rng = random.Random(seed)
    if seed is None:
        seed = new_seed(rng)
        rng = random.Random(seed)

    cap = rng.choice([2, 2, 3])
    n = 7 if cap == 2 else 9
    while True:
        keys = rng.sample(range(1, 41), n)
        directory, d, snaps = _simulate(keys, cap)
        nb = len({id(b) for b in directory})
        if 3 <= d <= 4 and nb >= n // cap + 1:
            break
    names = rng.sample(NAMES, n)
    width = max(k.bit_length() for k in keys)

    w = max(len(nm) for nm in names + ["Name"])
    rows_md = "MatrNr | Name\n" + "-" * 7 + "+" + "-" * (w + 1) + "\n"
    rows_md += "\n".join(f"{k:<6} | {nm}" for k, nm in zip(keys, names))
    prompt = (
        f"Fügen Sie die folgenden Tupel in dieser Reihenfolge in eine anfangs leere **erweiterbare "
        f"Hashtabelle** ein, welche ${cap}$ Einträge pro Bucket aufnehmen kann. Dabei soll die "
        "Matrikelnummer als Suchschlüssel verwendet werden.\n\n"
        f"```\n{rows_md}\n```\n\n"
        "Verwenden Sie als Hashverfahren die **inverse binäre Repräsentation** der Matrikelnummer, "
        "wie in der Vorlesung beschrieben. Die Hashtabelle startet mit globaler Tiefe $0$ und einem "
        "leeren Bucket."
    )

    hash_lines = "\n".join(f"- ${k}$ = ${format(k, 'b')}_2$ → inverse: ${rev_bits(k, width)}$" for k in keys)
    steps = [
        Step(
            "**Hashwerte:** Die inverse binäre Repräsentation ist die Binärdarstellung rückwärts "
            f"gelesen (niedrigstes Bit zuerst, hier auf {width} Bit aufgefüllt). Von diesem Wert "
            "werden die ersten $d$ Bits (globale Tiefe) zur Adressierung des Verzeichnisses benutzt.\n\n"
            + hash_lines
        ),
        Step(
            "**Regeln:** Passt der Schlüssel in den Ziel-Bucket, wird er einfach eingefügt. Ist der Bucket "
            "voll, wird er gesplittet (lokale Tiefe $t \\to t+1$, Einträge nach dem nächsten Bit verteilt). "
            "Gilt vor dem Split $t = d$, wird zuerst das Verzeichnis verdoppelt ($d \\to d+1$)."
        ),
    ]
    for (k, dd, snap, events), nm in zip(snaps, names):
        r = rev_bits(k, width)
        text = f"Füge ${k}$ ({nm}) ein: inverse Repräsentation ${r}$, Präfix ${r[:dd] if dd else 'ε'}$."
        if events:
            text += " " + "; ".join(events) + "."
        else:
            text += " Bucket hat noch Platz."
        steps.append(Step(text=text, diagram=_svg(snap, dd, cap, width, highlight=k)))

    final_snap = _snapshot(directory)
    dir_idx, buckets = final_snap
    final_answer = (
        f"Globale Tiefe $d={d}$, ${len(buckets)}$ Buckets.\n\n"
        + "\n".join(
            f"- ${dir_label(i, d)}$ → Bucket $\\{{{', '.join(map(str, buckets[bi][1]))}\\}}$ "
            f"(lokale Tiefe ${buckets[bi][0]}$)"
            for i, bi in enumerate(dir_idx)
        )
    )
    steps.append(Step(text="Endzustand der Hashtabelle:", diagram=_svg(final_snap, d, cap, width)))

    check_answers = [
        {"label": "Globale Tiefe d", "value": d, "type": "number"},
        {"label": "Anzahl Buckets", "value": len(buckets), "type": "number"},
    ]
    col_headers = ["Lokale Tiefe"] + [f"Schlüssel {i + 1}" for i in range(cap)]
    table_rows = []
    for i, bi in enumerate(dir_idx):
        depth, ks = buckets[bi]
        table_rows.append(
            {
                "label": dir_label(i, d),
                "cells": [depth] + [ks[c] if c < len(ks) else None for c in range(cap)],
            }
        )
    check_table = {
        "col_headers": col_headers,
        "rows": table_rows,
        "cell_hint": "Zeile = Verzeichniseintrag (Präfix der inversen Binärdarstellung). "
        "Schlüssel aufsteigend sortiert eintragen; leere Slots frei lassen.",
    }

    answers = {
        "keys": keys,
        "capacity": cap,
        "global_depth": d,
        "directory": [{"prefix": dir_label(i, d), "bucket": bi} for i, bi in enumerate(dir_idx)],
        "buckets": [{"local_depth": t, "keys": ks} for t, ks in buckets],
    }

    return Exercise(
        id=EXERCISE_ID,
        seed=seed,
        title=TITLE,
        prompt=prompt,
        steps=steps,
        answers=answers,
        final_answer=final_answer,
        check_answers=check_answers,
        check_table=check_table,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate an extendible-hashing exercise.")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()
    ex = generate(args.seed)
    print(f"[seed={ex.seed}] {ex.title}\n\n{ex.prompt}\n")
    for i, s in enumerate(ex.steps, 1):
        print(f"{i}. {s.text}")
    print("\n" + ex.final_answer)
