"""SQL trainer: seeded random SQL tasks over a mock database.

    generate(seed, schema_id="uni", topic=None) -> dict

The seed fixes both the table contents and the task (template + parameters),
so the server can rebuild the exact same database for every run/check request
from (seed, schema_id, topic) alone. The reference query is executed to make
sure its result is non-empty; otherwise another draw is taken.

Self-test:  python3 sql_trainer.py --check [N]
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
sys.path.append(str(Path(__file__).resolve().parent))

from core import new_seed  # noqa: E402
from sql_engine import build_db, run_query  # noqa: E402
from sql_schemas import SCHEMAS  # noqa: E402

EXERCISE_ID = "db-sql-trainer"
TITLE = "SQL-Trainer"
DEFAULT_SCHEMA = "uni"


def topics(schema_id: str = DEFAULT_SCHEMA) -> list[dict]:
    return [{"key": k, "label": label} for k, (label, _) in SCHEMAS[schema_id].TOPICS.items()]


def _pool(schema, topic: str | None):
    if topic and topic in schema.TOPICS:
        return [(topic, t) for t in schema.TOPICS[topic][1]]
    return [(k, t) for k, (_, ts) in schema.TOPICS.items() for t in ts]


def generate(seed: int | None = None, schema_id: str = DEFAULT_SCHEMA, topic: str | None = None) -> dict:
    if seed is None:
        seed = new_seed()
    schema = SCHEMAS[schema_id]
    rng = random.Random(seed)
    data = schema.generate_data(rng)
    conn = build_db(schema, data)
    pool = _pool(schema, topic)
    try:
        for _ in range(50):
            topic_key, template = rng.choice(pool)
            task = template(rng, data)
            if task and run_query(conn, task["sql"])["rows"]:
                break
        else:
            raise RuntimeError(f"no non-empty task found for seed {seed}")
    finally:
        conn.close()
    return {
        "id": EXERCISE_ID,
        "seed": seed,
        "schema_id": schema_id,
        "schema_title": schema.TITLE,
        "topic": topic if topic in schema.TOPICS else None,
        "task_topic": topic_key,
        "task_topic_label": schema.TOPICS[topic_key][0],
        "prompt": task["prompt"],
        "hint": task["hint"],
        "ordered": task["ordered"],
        "reference_sql": task["sql"],
        "data": data,
    }


def tables_for_display(schema, data) -> list[dict]:
    return [
        {"name": name, "columns": cols, "pk": pk, "rows": [list(r) for r in data[name]]}
        for name, (cols, pk) in schema.TABLES.items()
    ]


def _self_check(n: int) -> None:
    from sql_engine import compare

    for seed in range(n):
        for schema_id, schema in SCHEMAS.items():
            for topic in [None, *schema.TOPICS]:
                ex = generate(seed, schema_id, topic)
                conn = build_db(schema, ex["data"])
                ref = run_query(conn, ex["reference_sql"])
                assert ref["rows"], (seed, topic)
                assert compare(ref, ref, ex["ordered"])["correct"], (seed, topic)
                conn.close()
    print(f"ok: {n} seeds x all topics")


if __name__ == "__main__":
    if "--check" in sys.argv:
        idx = sys.argv.index("--check")
        _self_check(int(sys.argv[idx + 1]) if len(sys.argv) > idx + 1 else 200)
    else:
        ex = generate(int(sys.argv[1]) if len(sys.argv) > 1 else None)
        print(f"[seed {ex['seed']}] {ex['task_topic_label']}\n\n{ex['prompt']}\n\n{ex['reference_sql']}")
