"""Runs user SQL against a throwaway in-memory SQLite database and compares
result sets with a reference query.

Safety: every query gets a fresh `:memory:` DB built from the schema +
seeded data, an authorizer that only permits reads (no writes, ATTACH,
PRAGMA, ...), a single-statement restriction and a wall-clock timeout.
"""

from __future__ import annotations

import sqlite3
import time
from collections import Counter

TIMEOUT_S = 2.0
MAX_ROWS = 5000  # hard cap fetched from a query (guards against huge cross joins)
DISPLAY_ROWS = 300  # rows sent to the browser

_ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    getattr(sqlite3, "SQLITE_RECURSIVE", 33),
}


class QueryError(Exception):
    pass


def build_db(schema, data: dict[str, list[tuple]]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema.DDL)
    for table, rows in data.items():
        if rows:
            marks = ", ".join("?" * len(rows[0]))
            conn.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
    conn.commit()
    conn.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS else sqlite3.SQLITE_DENY)
    return conn


def run_query(conn: sqlite3.Connection, sql: str) -> dict:
    """-> {"columns": [...], "rows": [[...], ...]}; raises QueryError with a readable message."""
    sql = (sql or "").strip()
    if not sql:
        raise QueryError("Leere Anfrage.")
    if not sqlite3.complete_statement(sql if sql.endswith(";") else sql + ";"):
        raise QueryError("Anfrage ist unvollständig (z.B. offene Klammer oder Anführungszeichen).")

    deadline = time.monotonic() + TIMEOUT_S
    conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
    try:
        cur = conn.execute(sql)
        if cur.description is None:
            raise QueryError("Nur SELECT-Anfragen sind erlaubt.")
        rows = cur.fetchmany(MAX_ROWS + 1)
    except sqlite3.ProgrammingError as e:
        if "one statement" in str(e):
            raise QueryError("Bitte nur eine einzige Anfrage auf einmal ausführen.") from e
        raise QueryError(str(e)) from e
    except sqlite3.DatabaseError as e:
        msg = str(e)
        if msg == "interrupted":
            msg = f"Zeitlimit von {TIMEOUT_S:.0f}s überschritten (Endlosrekursion oder riesiges Kreuzprodukt?)."
        elif "not authorized" in msg:
            msg = "Nicht erlaubt: nur lesende SELECT-Anfragen sind zulässig."
        raise QueryError(msg) from e
    finally:
        conn.set_progress_handler(None, 0)
    if len(rows) > MAX_ROWS:
        raise QueryError(f"Ergebnis hat mehr als {MAX_ROWS} Zeilen — fehlt eine Join-Bedingung?")
    return {"columns": [d[0] for d in cur.description], "rows": [list(r) for r in rows]}


def _norm_value(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return ("n", round(float(v), 2))
    if v is None:
        return ("null", "")
    return ("s", str(v))


def _norm_rows(rows):
    return [tuple(_norm_value(v) for v in r) for r in rows]


def _display(row_key):
    out = []
    for kind, v in row_key:
        if kind == "null":
            out.append(None)
        elif kind == "n":
            out.append(int(v) if v == int(v) else v)
        else:
            out.append(v)
    return out


def compare(user: dict, ref: dict, ordered: bool) -> dict:
    """-> {"correct": bool, "message": str, "missing": [...], "extra": [...]}.
    Column names are ignored; column count/order, values and row multiplicity count."""
    ucols, rcols = len(user["columns"]), len(ref["columns"])
    if ucols != rcols:
        return {
            "correct": False,
            "message": f"Falsche Spaltenanzahl: deine Anfrage liefert {ucols}, erwartet sind {rcols}.",
            "missing": [],
            "extra": [],
        }
    urows, rrows = _norm_rows(user["rows"]), _norm_rows(ref["rows"])
    uc, rc = Counter(urows), Counter(rrows)
    missing = [_display(r) for r in (rc - uc).elements()]
    extra = [_display(r) for r in (uc - rc).elements()]
    if missing or extra:
        if not missing and set(uc) == set(rc):
            msg = "Richtige Zeilen, aber manche kommen zu oft vor — fehlt ein DISTINCT?"
        elif not extra and set(uc) == set(rc):
            msg = "Richtige Zeilen, aber manche fehlen als Duplikate."
        else:
            msg = f"Ergebnis stimmt nicht: {len(missing)} Zeile(n) fehlen, {len(extra)} Zeile(n) zu viel."
        return {"correct": False, "message": msg, "missing": missing, "extra": extra}
    if ordered and urows != rrows:
        return {
            "correct": False,
            "message": "Die Zeilen stimmen, aber die Reihenfolge nicht — prüfe dein ORDER BY.",
            "missing": [],
            "extra": [],
        }
    return {"correct": True, "message": "Richtig!", "missing": [], "extra": []}
