from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generator" / "databases"))

from flask import Flask, abort, jsonify, render_template, request  # noqa: E402

import bst_visualizer_state  # noqa: E402
import heap_visualizer_state  # noqa: E402
import progress_db  # noqa: E402
import rb_visualizer_state  # noqa: E402
import registry  # noqa: E402
import sql_engine  # noqa: E402
import sql_trainer  # noqa: E402
from sql_schemas import SCHEMAS  # noqa: E402
import study_log_db  # noqa: E402

app = Flask(__name__)

_VALID_ASSESSMENTS = {"red", "yellow", "green"}


def _exercise_to_dict(ex) -> dict:
    return {
        "id": ex.id,
        "seed": ex.seed,
        "title": ex.title,
        "prompt": ex.prompt,
        "steps": [{"text": s.text, "diagram": s.diagram} for s in ex.steps],
        "answers": ex.answers,
        "diagram": ex.diagram,
        "final_answer": ex.final_answer,
        "check_answers": ex.check_answers,
        "check_table": ex.check_table,
        "check_grids": getattr(ex, "check_grids", []),
    }


def _current_semester(today: date | None = None) -> str:
    """Oct-Mar is the winter semester named after its starting year, Apr-Sep summer."""
    today = today or date.today()
    if today.month >= 10:
        return f"{today.year % 100:02d}w"
    if today.month <= 3:
        return f"{(today.year - 1) % 100:02d}w"
    return f"{today.year % 100:02d}s"


@app.route("/")
def index():
    semesters = sorted(
        {cat["semester"] for cat in registry.CATEGORIES.values()} | {_current_semester()},
        key=registry.semester_sort_key,
        reverse=True,
    )
    return render_template(
        "index.html",
        categories=registry.CATEGORIES,
        semesters=semesters,
        default_semester=_current_semester(),
    )


@app.route("/subject/<category_key>")
def subject_page(category_key):
    category = registry.CATEGORIES.get(category_key)
    if category is None:
        abort(404)
    return render_template("subject.html", category=category)


@app.route("/exercise/<exercise_id>")
def exercise_page(exercise_id):
    try:
        module = registry.get_module(exercise_id)
    except KeyError:
        abort(404)
    return render_template("exercise.html", exercise_id=exercise_id, title=module.TITLE)


@app.route("/api/exercise/<exercise_id>/new")
def api_new_exercise(exercise_id):
    try:
        module = registry.get_module(exercise_id)
    except KeyError:
        abort(404)
    return jsonify(_exercise_to_dict(module.generate(None)))


@app.route("/api/exercise/<exercise_id>/seed/<int:seed>")
def api_exercise_by_seed(exercise_id, seed):
    try:
        module = registry.get_module(exercise_id)
    except KeyError:
        abort(404)
    return jsonify(_exercise_to_dict(module.generate(seed)))


@app.route("/progress")
def progress_page():
    return render_template("progress.html")


@app.route("/api/progress", methods=["GET"])
def api_progress_get():
    stats = progress_db.get_stats()
    result = []
    for category in registry.CATEGORIES.values():
        items = {eid: info["label"] for eid, info in category["exercises"].items()}
        items.update(category.get("tracked", {}))
        for exercise_id, label in items.items():
            s = stats.get(exercise_id, {"total": 0, "correct": 0, "last_attempt": None})
            total = s["total"]
            correct = s["correct"]
            result.append(
                {
                    "id": exercise_id,
                    "title": label,
                    "category": category["label"],
                    "total": total,
                    "correct": correct,
                    "wrong": total - correct,
                    "last_attempt": s["last_attempt"],
                }
            )
    return jsonify(result)


@app.route("/api/progress", methods=["POST"])
def api_progress_post():
    data = request.get_json(force=True, silent=True) or {}
    exercise_id = data.get("exercise_id")
    if not exercise_id or exercise_id not in _all_exercise_ids():
        abort(400)
    progress_db.record_attempt(exercise_id, bool(data.get("correct")), data.get("seed"))
    return jsonify({"status": "ok"})


def _all_exercise_ids() -> set[str]:
    return {
        exercise_id
        for category in registry.CATEGORIES.values()
        for exercise_id in [*category["exercises"], *category.get("tracked", {})]
    }


def _is_valid_date(s: str) -> bool:
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


@app.route("/log")
def study_log_page():
    return render_template("study_log.html")


@app.route("/api/log", methods=["GET"])
def api_log_get():
    start = request.args.get("start")
    end = request.args.get("end")
    if not _is_valid_date(start) or not _is_valid_date(end):
        abort(400)
    return jsonify(study_log_db.get_entries_in_range(start, end))


@app.route("/api/log", methods=["POST"])
def api_log_post():
    data = request.get_json(force=True, silent=True) or {}
    log_date = (data.get("date") or "").strip()
    subject = (data.get("subject") or "").strip()
    topic = (data.get("topic") or "").strip()
    assessment = (data.get("assessment") or "").strip().lower()
    notes = (data.get("notes") or "").strip()
    if not _is_valid_date(log_date) or not subject or not topic or assessment not in _VALID_ASSESSMENTS:
        abort(400)
    entry = study_log_db.add_entry(log_date, subject, topic, assessment, notes)
    return jsonify(entry), 201


@app.route("/api/log/<int:entry_id>", methods=["DELETE"])
def api_log_delete(entry_id):
    if not study_log_db.delete_entry(entry_id):
        abort(404)
    return jsonify({"status": "ok"})


@app.route("/api/log/subjects")
def api_log_subjects():
    known = [cat["label"] for cat in registry.CATEGORIES.values()]
    logged = study_log_db.get_distinct_subjects()
    return jsonify(sorted(set(known) | set(logged)))


@app.route("/api/exams", methods=["GET"])
def api_exams_get():
    start = request.args.get("start")
    end = request.args.get("end")
    if not _is_valid_date(start) or not _is_valid_date(end):
        abort(400)
    return jsonify(study_log_db.get_exams_in_range(start, end))


@app.route("/api/exams", methods=["POST"])
def api_exams_post():
    data = request.get_json(force=True, silent=True) or {}
    exam_date = (data.get("date") or "").strip()
    subject = (data.get("subject") or "").strip()
    label = (data.get("label") or "").strip()
    if not _is_valid_date(exam_date):
        abort(400)
    entry = study_log_db.add_exam(exam_date, subject, label)
    return jsonify(entry), 201


@app.route("/api/exams/<int:exam_id>", methods=["DELETE"])
def api_exams_delete(exam_id):
    if not study_log_db.delete_exam(exam_id):
        abort(404)
    return jsonify({"status": "ok"})


@app.route("/tools/red-black-tree")
def rb_visualizer_page():
    return render_template("rb_visualizer.html")


@app.route("/api/rbtree/state")
def api_rbtree_state():
    return jsonify(rb_visualizer_state.get_state())


@app.route("/api/rbtree/insert", methods=["POST"])
def api_rbtree_insert():
    data = request.get_json(force=True, silent=True) or {}
    key = data.get("key")
    if not isinstance(key, int) or isinstance(key, bool):
        abort(400)
    return jsonify(rb_visualizer_state.insert(key))


@app.route("/api/rbtree/delete", methods=["POST"])
def api_rbtree_delete():
    data = request.get_json(force=True, silent=True) or {}
    key = data.get("key")
    if not isinstance(key, int) or isinstance(key, bool):
        abort(400)
    return jsonify(rb_visualizer_state.delete(key))


@app.route("/api/rbtree/reset", methods=["POST"])
def api_rbtree_reset():
    return jsonify(rb_visualizer_state.reset())


@app.route("/api/rbtree/bulk", methods=["POST"])
def api_rbtree_bulk():
    data = request.get_json(force=True, silent=True) or {}
    text = data.get("text", "")
    if not isinstance(text, str):
        abort(400)
    return jsonify(rb_visualizer_state.bulk_load(text))


@app.route("/tools/bst")
def bst_visualizer_page():
    return render_template("bst_visualizer.html")


@app.route("/api/bst/state")
def api_bst_state():
    return jsonify(bst_visualizer_state.get_state())


@app.route("/api/bst/insert", methods=["POST"])
def api_bst_insert():
    data = request.get_json(force=True, silent=True) or {}
    key = data.get("key")
    if not isinstance(key, int) or isinstance(key, bool):
        abort(400)
    return jsonify(bst_visualizer_state.insert(key))


@app.route("/api/bst/delete", methods=["POST"])
def api_bst_delete():
    data = request.get_json(force=True, silent=True) or {}
    key = data.get("key")
    if not isinstance(key, int) or isinstance(key, bool):
        abort(400)
    return jsonify(bst_visualizer_state.delete(key))


@app.route("/api/bst/reset", methods=["POST"])
def api_bst_reset():
    return jsonify(bst_visualizer_state.reset())


@app.route("/tools/heap")
def heap_visualizer_page():
    return render_template("heap_visualizer.html")


@app.route("/api/heap/state")
def api_heap_state():
    return jsonify(heap_visualizer_state.get_state())


@app.route("/api/heap/insert", methods=["POST"])
def api_heap_insert():
    data = request.get_json(force=True, silent=True) or {}
    key = data.get("key")
    if not isinstance(key, int) or isinstance(key, bool):
        abort(400)
    return jsonify(heap_visualizer_state.insert(key))


@app.route("/api/heap/delete", methods=["POST"])
def api_heap_delete():
    data = request.get_json(force=True, silent=True) or {}
    key = data.get("key")
    if not isinstance(key, int) or isinstance(key, bool):
        abort(400)
    return jsonify(heap_visualizer_state.delete(key))


@app.route("/api/heap/reset", methods=["POST"])
def api_heap_reset():
    return jsonify(heap_visualizer_state.reset())


@app.route("/tools/sql-trainer")
def sql_trainer_page():
    return render_template("sql_trainer.html", topics=sql_trainer.topics())


def _sql_exercise(seed: int | None, schema_id: str | None, topic: str | None) -> dict:
    schema_id = schema_id or sql_trainer.DEFAULT_SCHEMA
    if schema_id not in SCHEMAS:
        abort(400)
    return sql_trainer.generate(seed, schema_id, topic or None)


def _sql_public(ex: dict) -> dict:
    """Exercise as sent to the browser before solving (no reference query)."""
    schema = SCHEMAS[ex["schema_id"]]
    return {
        "seed": ex["seed"],
        "schema_id": ex["schema_id"],
        "schema_title": ex["schema_title"],
        "topic": ex["topic"],
        "task_topic_label": ex["task_topic_label"],
        "prompt": ex["prompt"],
        "hint": ex["hint"],
        "ordered": ex["ordered"],
        "tables": sql_trainer.tables_for_display(schema, ex["data"]),
    }


def _sql_run(ex: dict, sql: str) -> dict:
    conn = sql_engine.build_db(SCHEMAS[ex["schema_id"]], ex["data"])
    try:
        return sql_engine.run_query(conn, sql)
    finally:
        conn.close()


def _sql_request_exercise() -> tuple[dict, str]:
    data = request.get_json(force=True, silent=True) or {}
    seed, sql = data.get("seed"), data.get("sql")
    if not isinstance(seed, int) or isinstance(seed, bool) or not isinstance(sql, str):
        abort(400)
    return _sql_exercise(seed, data.get("schema"), data.get("topic")), sql


def _truncate(result: dict) -> dict:
    rows = result["rows"]
    return {
        "columns": result["columns"],
        "rows": rows[: sql_engine.DISPLAY_ROWS],
        "total_rows": len(rows),
    }


@app.route("/api/sql/new")
def api_sql_new():
    return jsonify(_sql_public(_sql_exercise(None, request.args.get("schema"), request.args.get("topic"))))


@app.route("/api/sql/seed/<int:seed>")
def api_sql_seed(seed):
    return jsonify(_sql_public(_sql_exercise(seed, request.args.get("schema"), request.args.get("topic"))))


@app.route("/api/sql/run", methods=["POST"])
def api_sql_run():
    ex, sql = _sql_request_exercise()
    try:
        return jsonify({"result": _truncate(_sql_run(ex, sql))})
    except sql_engine.QueryError as e:
        return jsonify({"error": str(e)})


@app.route("/api/sql/check", methods=["POST"])
def api_sql_check():
    ex, sql = _sql_request_exercise()
    try:
        user = _sql_run(ex, sql)
    except sql_engine.QueryError as e:
        return jsonify({"error": str(e)})
    verdict = sql_engine.compare(user, _sql_run(ex, ex["reference_sql"]), ex["ordered"])
    progress_db.record_attempt(sql_trainer.EXERCISE_ID, verdict["correct"], ex["seed"])
    return jsonify({"result": _truncate(user), "verdict": verdict})


@app.route("/api/sql/solution", methods=["POST"])
def api_sql_solution():
    data = request.get_json(force=True, silent=True) or {}
    seed = data.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool):
        abort(400)
    ex = _sql_exercise(seed, data.get("schema"), data.get("topic"))
    return jsonify({"sql": ex["reference_sql"], "result": _truncate(_sql_run(ex, ex["reference_sql"]))})


if __name__ == "__main__":
    app.run(debug=True, port=5050)
