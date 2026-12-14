"""Uni-Schema (Kemper/Eickler) for the SQL trainer.

The base data is the well-known lecture example (Sokrates, Russel, Kant,
Xenokrates, ...). Per seed it is varied a little -- extra students, shifted
semesters, extra enrolments and exams -- so answers can't be memorised while
the schema stays familiar.

Every task template is `fn(rng, data) -> dict | None` with keys
`prompt`, `sql` (reference query), `ordered` (row order is graded) and
`hint`. Parameters are drawn from the generated data so the reference
result is never trivially empty; the trainer retries if it is anyway.
"""

from __future__ import annotations

import random

SCHEMA_ID = "uni"
TITLE = "Uni-Schema"

DDL = """
CREATE TABLE Studenten (
    MatrNr     INTEGER PRIMARY KEY,
    Name       TEXT NOT NULL,
    Semester   INTEGER NOT NULL
);
CREATE TABLE Professoren (
    PersNr     INTEGER PRIMARY KEY,
    Name       TEXT NOT NULL,
    Rang       TEXT NOT NULL CHECK (Rang IN ('C2', 'C3', 'C4')),
    Raum       INTEGER UNIQUE
);
CREATE TABLE Assistenten (
    PersNr     INTEGER PRIMARY KEY,
    Name       TEXT NOT NULL,
    Fachgebiet TEXT,
    Boss       INTEGER REFERENCES Professoren(PersNr)
);
CREATE TABLE Vorlesungen (
    VorlNr     INTEGER PRIMARY KEY,
    Titel      TEXT NOT NULL,
    SWS        INTEGER NOT NULL,
    gelesenVon INTEGER REFERENCES Professoren(PersNr)
);
CREATE TABLE voraussetzen (
    Vorgaenger INTEGER REFERENCES Vorlesungen(VorlNr),
    Nachfolger INTEGER REFERENCES Vorlesungen(VorlNr),
    PRIMARY KEY (Vorgaenger, Nachfolger)
);
CREATE TABLE hoeren (
    MatrNr     INTEGER REFERENCES Studenten(MatrNr),
    VorlNr     INTEGER REFERENCES Vorlesungen(VorlNr),
    PRIMARY KEY (MatrNr, VorlNr)
);
CREATE TABLE pruefen (
    MatrNr     INTEGER REFERENCES Studenten(MatrNr),
    VorlNr     INTEGER REFERENCES Vorlesungen(VorlNr),
    PersNr     INTEGER REFERENCES Professoren(PersNr),
    Note       REAL CHECK (Note BETWEEN 1.0 AND 5.0),
    PRIMARY KEY (MatrNr, VorlNr)
);
"""

# table -> (columns, primary-key columns), in display order
TABLES: dict[str, tuple[list[str], list[str]]] = {
    "Studenten": (["MatrNr", "Name", "Semester"], ["MatrNr"]),
    "Professoren": (["PersNr", "Name", "Rang", "Raum"], ["PersNr"]),
    "Assistenten": (["PersNr", "Name", "Fachgebiet", "Boss"], ["PersNr"]),
    "Vorlesungen": (["VorlNr", "Titel", "SWS", "gelesenVon"], ["VorlNr"]),
    "voraussetzen": (["Vorgaenger", "Nachfolger"], ["Vorgaenger", "Nachfolger"]),
    "hoeren": (["MatrNr", "VorlNr"], ["MatrNr", "VorlNr"]),
    "pruefen": (["MatrNr", "VorlNr", "PersNr", "Note"], ["MatrNr", "VorlNr"]),
}

_BASE_PROFESSOREN = [
    (2125, "Sokrates", "C4", 226),
    (2126, "Russel", "C4", 232),
    (2127, "Kopernikus", "C3", 310),
    (2133, "Popper", "C3", 52),
    (2134, "Augustinus", "C3", 309),
    (2136, "Curie", "C4", 36),
    (2137, "Kant", "C4", 7),
]
_BASE_STUDENTEN = [
    (24002, "Xenokrates", 18),
    (25403, "Jonas", 12),
    (26120, "Fichte", 10),
    (26830, "Aristoxenos", 8),
    (27550, "Schopenhauer", 6),
    (28106, "Carnap", 3),
    (29120, "Theophrastos", 2),
    (29555, "Feuerbach", 2),
]
_BASE_VORLESUNGEN = [
    (5001, "Grundzüge", 4, 2137),
    (5041, "Ethik", 4, 2125),
    (5043, "Erkenntnistheorie", 3, 2126),
    (5049, "Mäeutik", 2, 2125),
    (4052, "Logik", 4, 2125),
    (5052, "Wissenschaftstheorie", 3, 2126),
    (5216, "Bioethik", 2, 2126),
    (5259, "Der Wiener Kreis", 2, 2133),
    (5022, "Glaube und Wissen", 2, 2134),
    (4630, "Die 3 Kritiken", 4, 2137),
]
_BASE_VORAUSSETZEN = [
    (5001, 5041), (5001, 5043), (5001, 5049), (5041, 5216),
    (5043, 5052), (5041, 5052), (5052, 5259),
]
_BASE_HOEREN = [
    (26120, 5001), (27550, 5001), (27550, 4052), (28106, 5041),
    (28106, 5052), (28106, 5216), (28106, 5259), (29120, 5001),
    (29120, 5041), (29120, 5049), (29555, 5022), (25403, 5022),
    (29555, 5001),
]
_BASE_ASSISTENTEN = [
    (3002, "Platon", "Ideenlehre", 2125),
    (3003, "Aristoteles", "Syllogistik", 2125),
    (3004, "Wittgenstein", "Sprachtheorie", 2126),
    (3005, "Rhetikus", "Planetenbewegung", 2127),
    (3006, "Newton", "Keplersche Gesetze", 2127),
    (3007, "Spinoza", "Gott und Natur", 2134),
]
_BASE_PRUEFEN = [
    (28106, 5001, 2126, 1.0),
    (25403, 5041, 2125, 2.0),
    (27550, 4630, 2137, 2.0),
]

_EXTRA_STUDENT_NAMES = [
    "Hegel", "Leibniz", "Descartes", "Hume", "Locke", "Nietzsche", "Hobbes",
    "Rousseau", "Voltaire", "Arendt", "Beauvoir", "Diogenes", "Epikur",
    "Seneca", "Thales", "Heraklit", "Pythagoras", "Demokrit", "Zenon", "Boethius",
]
_EXTRA_VORLESUNGEN = [
    ("Metaphysik", 4), ("Ästhetik", 2), ("Rhetorik", 3), ("Dialektik", 3),
    ("Naturphilosophie", 2), ("Sprachphilosophie", 3),
]
_GRADES = [1.0, 1.3, 1.7, 2.0, 2.3, 2.7, 3.0, 3.3, 3.7, 4.0, 5.0]


def generate_data(rng: random.Random) -> dict[str, list[tuple]]:
    professoren = list(_BASE_PROFESSOREN)
    assistenten = list(_BASE_ASSISTENTEN)

    studenten = [(m, n, max(1, s + rng.randint(-1, 2))) for m, n, s in _BASE_STUDENTEN]
    used_matr = {m for m, _, _ in studenten}
    for name in rng.sample(_EXTRA_STUDENT_NAMES, rng.randint(3, 6)):
        matr = rng.randint(24000, 29999)
        while matr in used_matr:
            matr = rng.randint(24000, 29999)
        used_matr.add(matr)
        studenten.append((matr, name, rng.randint(1, 14)))

    vorlesungen = list(_BASE_VORLESUNGEN)
    lecturers = [p for p, _, _, _ in professoren]
    for i, (titel, sws) in enumerate(rng.sample(_EXTRA_VORLESUNGEN, rng.randint(1, 3))):
        vorlesungen.append((5300 + 10 * i + rng.randint(0, 9), titel, sws, rng.choice(lecturers)))

    voraussetzen = list(_BASE_VORAUSSETZEN)
    extra_vorl = [v for v, _, _, _ in vorlesungen[len(_BASE_VORLESUNGEN):]]
    for v in extra_vorl:
        if rng.random() < 0.6:
            voraussetzen.append((rng.choice([5001, 5041, 5043, 4052]), v))

    hoeren = set(_BASE_HOEREN)
    all_vorl = [v for v, _, _, _ in vorlesungen]
    for matr, _, _ in studenten:
        for v in rng.sample(all_vorl, rng.randint(0, 3)):
            hoeren.add((matr, v))

    # one diligent student per kind of "for all" task, so division queries aren't always empty
    by_prof: dict[int, list[int]] = {}
    by_sws: dict[int, list[int]] = {}
    for v, _, sws, p in vorlesungen:
        by_prof.setdefault(p, []).append(v)
        by_sws.setdefault(sws, []).append(v)
    group_prof = rng.choice([vs for vs in by_prof.values() if len(vs) >= 2])
    group_sws = rng.choice(list(by_sws.values()))
    matrs = [m for m, _, _ in studenten]
    for group in (group_prof, group_sws):
        matr = rng.choice(matrs)
        hoeren.update((matr, v) for v in group)

    gelesen = {v: p for v, _, _, p in vorlesungen}
    pruefen = {(m, v): (m, v, p, n) for m, v, p, n in _BASE_PRUEFEN}
    for m, v in rng.sample(sorted(hoeren), rng.randint(4, 8)):
        pruefen.setdefault((m, v), (m, v, gelesen[v], rng.choice(_GRADES)))

    return {
        "Studenten": sorted(studenten),
        "Professoren": professoren,
        "Assistenten": assistenten,
        "Vorlesungen": sorted(vorlesungen),
        "voraussetzen": sorted(voraussetzen),
        "hoeren": sorted(hoeren),
        "pruefen": sorted(pruefen.values()),
    }


# ---------------------------------------------------------------- helpers


def _q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def _profs_with_lectures(data, min_count=1):
    counts: dict[int, int] = {}
    for _, _, _, p in data["Vorlesungen"]:
        counts[p] = counts.get(p, 0) + 1
    return [(p, n) for p, n, _, _ in data["Professoren"] if counts.get(p, 0) >= min_count]


def _attended_lectures(data):
    attended = {v for _, v in data["hoeren"]}
    return [t for v, t, _, _ in data["Vorlesungen"] if v in attended]


def _hears_all(data, vorl_nrs) -> bool:
    heard: dict[int, set[int]] = {}
    for m, v in data["hoeren"]:
        heard.setdefault(m, set()).add(v)
    return any(set(vorl_nrs) <= vs for vs in heard.values())


def _lectures_with_prereq(data):
    nachfolger = {n for _, n in data["voraussetzen"]}
    return [t for v, t, _, _ in data["Vorlesungen"] if v in nachfolger]


# ---------------------------------------------------------------- tasks
# Each returns dict(prompt, sql, ordered, hint). Prompts name the exact
# output columns (in order), since grading compares column count + values.


def t_semester_min(rng, data):
    s = rng.randint(3, 10)
    return dict(
        prompt=f"Gib **MatrNr** und **Name** aller Studenten aus, die mindestens im {s}. Semester sind.",
        sql=f"SELECT MatrNr, Name\nFROM Studenten\nWHERE Semester >= {s};",
        ordered=False,
        hint="Einfache Selektion mit WHERE.",
    )


def t_semester_between_sorted(rng, data):
    a = rng.randint(1, 6)
    b = a + rng.randint(3, 6)
    return dict(
        prompt=(
            f"Gib **Name** und **Semester** aller Studenten aus, die zwischen dem {a}. und {b}. Semester "
            f"(jeweils einschließlich) sind. Sortiere absteigend nach Semester, bei Gleichstand aufsteigend nach Name."
        ),
        sql=f"SELECT Name, Semester\nFROM Studenten\nWHERE Semester BETWEEN {a} AND {b}\nORDER BY Semester DESC, Name ASC;",
        ordered=True,
        hint="BETWEEN ist inklusiv. ORDER BY mit zwei Sortierschlüsseln.",
    )


def t_lectures_sws(rng, data):
    s = rng.choice(sorted({sws for _, _, sws, _ in data["Vorlesungen"]}))
    return dict(
        prompt=f"Gib die **Titel** aller Vorlesungen mit genau {s} SWS aus.",
        sql=f"SELECT Titel\nFROM Vorlesungen\nWHERE SWS = {s};",
        ordered=False,
        hint="Selektion auf der Tabelle Vorlesungen.",
    )


def t_profs_rang_sorted(rng, data):
    rang = rng.choice(["C3", "C4"])
    return dict(
        prompt=f"Gib **Name** und **Raum** aller Professoren mit Rang {rang} aus, aufsteigend sortiert nach Raum.",
        sql=f"SELECT Name, Raum\nFROM Professoren\nWHERE Rang = '{rang}'\nORDER BY Raum;",
        ordered=True,
        hint="Rang ist ein String, also in einfachen Anführungszeichen vergleichen.",
    )


def t_name_like(rng, data):
    letter = rng.choice([n for _, n, _ in data["Studenten"]])[0]
    return dict(
        prompt=f"Gib die **Namen** aller Studenten aus, deren Name mit dem Buchstaben „{letter}“ beginnt.",
        sql=f"SELECT Name\nFROM Studenten\nWHERE Name LIKE '{letter}%';",
        ordered=False,
        hint="LIKE mit dem Platzhalter % (beliebig viele Zeichen).",
    )


def t_title_contains(rng, data):
    titles = [t for _, t, _, _ in data["Vorlesungen"]]
    candidates = [s for s in ["ethik", "theorie", "Wissen", "ik", "Die"] if any(s in t for t in titles)]
    s = rng.choice(candidates)
    return dict(
        prompt=f"Gib **VorlNr** und **Titel** aller Vorlesungen aus, deren Titel die Zeichenfolge „{s}“ enthält.",
        sql=f"SELECT VorlNr, Titel\nFROM Vorlesungen\nWHERE Titel LIKE '%{s}%';",
        ordered=False,
        hint="LIKE mit % auf beiden Seiten.",
    )


def t_lectures_of_prof(rng, data):
    _, name = rng.choice(_profs_with_lectures(data))
    return dict(
        prompt=f"Gib **Titel** und **SWS** aller Vorlesungen aus, die von Professor/in {name} gelesen werden.",
        sql=(
            "SELECT v.Titel, v.SWS\nFROM Vorlesungen v\n"
            f"JOIN Professoren p ON v.gelesenVon = p.PersNr\nWHERE p.Name = {_q(name)};"
        ),
        ordered=False,
        hint="Join Vorlesungen ⋈ Professoren über gelesenVon = PersNr.",
    )


def t_students_of_lecture(rng, data):
    titel = rng.choice(_attended_lectures(data))
    return dict(
        prompt=f"Gib **MatrNr** und **Name** aller Studenten aus, die die Vorlesung „{titel}“ hören.",
        sql=(
            "SELECT s.MatrNr, s.Name\nFROM Studenten s\n"
            "JOIN hoeren h ON s.MatrNr = h.MatrNr\n"
            f"JOIN Vorlesungen v ON h.VorlNr = v.VorlNr\nWHERE v.Titel = {_q(titel)};"
        ),
        ordered=False,
        hint="Drei Tabellen: Studenten ⋈ hoeren ⋈ Vorlesungen.",
    )


def t_students_of_prof(rng, data):
    _, name = rng.choice(_profs_with_lectures(data))
    return dict(
        prompt=(
            f"Gib die **Namen** aller Studenten aus, die mindestens eine Vorlesung von Professor/in {name} hören. "
            "Jeder Name soll nur einmal vorkommen."
        ),
        sql=(
            "SELECT DISTINCT s.Name\nFROM Studenten s\n"
            "JOIN hoeren h ON s.MatrNr = h.MatrNr\n"
            "JOIN Vorlesungen v ON h.VorlNr = v.VorlNr\n"
            f"JOIN Professoren p ON v.gelesenVon = p.PersNr\nWHERE p.Name = {_q(name)};"
        ),
        ordered=False,
        hint="Vier Tabellen joinen, Duplikate mit DISTINCT entfernen.",
    )


def t_assistants_boss(rng, data):
    return dict(
        prompt="Gib für jeden Assistenten den **Namen des Assistenten** und den **Namen seines Bosses** aus.",
        sql="SELECT a.Name, p.Name\nFROM Assistenten a\nJOIN Professoren p ON a.Boss = p.PersNr;",
        ordered=False,
        hint="Join über Boss = PersNr; beide Tabellen haben eine Spalte Name, also Aliase verwenden.",
    )


def t_direct_prereqs(rng, data):
    titel = rng.choice(_lectures_with_prereq(data))
    return dict(
        prompt=f"Gib die **Titel** aller direkten Voraussetzungen der Vorlesung „{titel}“ aus.",
        sql=(
            "SELECT vg.Titel\nFROM voraussetzen r\n"
            "JOIN Vorlesungen vg ON r.Vorgaenger = vg.VorlNr\n"
            "JOIN Vorlesungen nf ON r.Nachfolger = nf.VorlNr\n"
            f"WHERE nf.Titel = {_q(titel)};"
        ),
        ordered=False,
        hint="Vorlesungen kommt zweimal vor (Vorgänger und Nachfolger), also zwei Aliase.",
    )


def t_exams_good(rng, data):
    note = rng.choice([2.0, 2.3, 2.7, 3.0])
    return dict(
        prompt=(
            f"Gib für alle Prüfungen mit einer Note besser als oder gleich {note} den **Namen des Studenten**, "
            "den **Titel der Vorlesung**, den **Namen des Prüfers** und die **Note** aus. "
            "Sortiere aufsteigend nach Note, bei Gleichstand nach Studentenname."
        ),
        sql=(
            "SELECT s.Name, v.Titel, p.Name, pr.Note\nFROM pruefen pr\n"
            "JOIN Studenten s ON pr.MatrNr = s.MatrNr\n"
            "JOIN Vorlesungen v ON pr.VorlNr = v.VorlNr\n"
            "JOIN Professoren p ON pr.PersNr = p.PersNr\n"
            f"WHERE pr.Note <= {note}\nORDER BY pr.Note, s.Name;"
        ),
        ordered=True,
        hint="„Besser“ heißt numerisch kleiner. pruefen mit drei Tabellen joinen.",
    )


def t_count_per_semester(rng, data):
    return dict(
        prompt="Gib für jedes Semester, in dem es Studenten gibt, das **Semester** und die **Anzahl der Studenten** aus, aufsteigend nach Semester.",
        sql="SELECT Semester, COUNT(*)\nFROM Studenten\nGROUP BY Semester\nORDER BY Semester;",
        ordered=True,
        hint="GROUP BY Semester mit COUNT(*).",
    )


def t_sws_per_prof(rng, data):
    return dict(
        prompt=(
            "Gib für jede/n Professor/in, der/die mindestens eine Vorlesung liest, den **Namen** und die "
            "**Summe der SWS** aller gelesenen Vorlesungen aus. Sortiere absteigend nach Summe, bei Gleichstand nach Name."
        ),
        sql=(
            "SELECT p.Name, SUM(v.SWS)\nFROM Professoren p\n"
            "JOIN Vorlesungen v ON v.gelesenVon = p.PersNr\n"
            "GROUP BY p.PersNr, p.Name\nORDER BY SUM(v.SWS) DESC, p.Name;"
        ),
        ordered=True,
        hint="Join, dann GROUP BY über den Professor und SUM(SWS).",
    )


def t_listeners_having(rng, data):
    counts: dict[int, int] = {}
    for _, v in data["hoeren"]:
        counts[v] = counts.get(v, 0) + 1
    k = rng.choice(sorted(set(counts.values())))
    return dict(
        prompt=f"Gib **Titel** und **Anzahl der Hörer** aller Vorlesungen aus, die von mindestens {k} Studenten gehört werden.",
        sql=(
            "SELECT v.Titel, COUNT(*)\nFROM Vorlesungen v\n"
            "JOIN hoeren h ON v.VorlNr = h.VorlNr\n"
            f"GROUP BY v.VorlNr, v.Titel\nHAVING COUNT(*) >= {k};"
        ),
        ordered=False,
        hint="Bedingungen auf Aggregaten gehören in HAVING, nicht in WHERE.",
    )


def t_avg_grade_per_student(rng, data):
    return dict(
        prompt="Gib für jeden Studenten, der mindestens eine Prüfung abgelegt hat, den **Namen** und die **Durchschnittsnote** aus.",
        sql=(
            "SELECT s.Name, AVG(pr.Note)\nFROM Studenten s\n"
            "JOIN pruefen pr ON s.MatrNr = pr.MatrNr\nGROUP BY s.MatrNr, s.Name;"
        ),
        ordered=False,
        hint="AVG(Note) gruppiert pro Student (Werte werden auf 2 Nachkommastellen verglichen).",
    )


def t_avg_semester(rng, data):
    return dict(
        prompt="Berechne die **durchschnittliche Semesterzahl** aller Studenten (ein einziger Wert).",
        sql="SELECT AVG(Semester)\nFROM Studenten;",
        ordered=False,
        hint="Aggregatfunktion ohne GROUP BY.",
    )


def t_students_many_lectures(rng, data):
    counts: dict[int, int] = {}
    for m, _ in data["hoeren"]:
        counts[m] = counts.get(m, 0) + 1
    k = rng.choice(sorted(set(counts.values()))[:-1] or [1])
    return dict(
        prompt=f"Gib **Name** und **Anzahl gehörter Vorlesungen** aller Studenten aus, die mehr als {k} Vorlesungen hören.",
        sql=(
            "SELECT s.Name, COUNT(*)\nFROM Studenten s\n"
            "JOIN hoeren h ON s.MatrNr = h.MatrNr\n"
            f"GROUP BY s.MatrNr, s.Name\nHAVING COUNT(*) > {k};"
        ),
        ordered=False,
        hint="GROUP BY + HAVING COUNT(*) > k.",
    )


def t_above_avg_semester(rng, data):
    return dict(
        prompt="Gib **Name** und **Semester** aller Studenten aus, die in einem höheren Semester als der Durchschnitt aller Studenten sind.",
        sql="SELECT Name, Semester\nFROM Studenten\nWHERE Semester > (SELECT AVG(Semester) FROM Studenten);",
        ordered=False,
        hint="Skalare Unteranfrage im WHERE.",
    )


def t_max_sws(rng, data):
    return dict(
        prompt="Gib **Titel** und **SWS** der Vorlesung(en) mit den meisten SWS aus.",
        sql="SELECT Titel, SWS\nFROM Vorlesungen\nWHERE SWS = (SELECT MAX(SWS) FROM Vorlesungen);",
        ordered=False,
        hint="Unteranfrage mit MAX — oder >= ALL.",
    )


def t_students_no_lectures(rng, data):
    return dict(
        prompt="Gib **MatrNr** und **Name** aller Studenten aus, die keine einzige Vorlesung hören.",
        sql=(
            "SELECT s.MatrNr, s.Name\nFROM Studenten s\n"
            "WHERE NOT EXISTS (SELECT * FROM hoeren h WHERE h.MatrNr = s.MatrNr);"
        ),
        ordered=False,
        hint="NOT EXISTS mit korrelierter Unteranfrage (oder NOT IN).",
    )


def t_profs_no_lectures(rng, data):
    return dict(
        prompt="Gib die **Namen** aller Professoren aus, die keine Vorlesung lesen.",
        sql="SELECT Name\nFROM Professoren\nWHERE PersNr NOT IN (SELECT gelesenVon FROM Vorlesungen);",
        ordered=False,
        hint="NOT IN oder NOT EXISTS.",
    )


def t_lecture_a_not_b(rng, data):
    titles = _attended_lectures(data)
    a, b = rng.sample(titles, 2)
    return dict(
        prompt=f"Gib die **Namen** aller Studenten aus, die „{a}“ hören, aber **nicht** „{b}“.",
        sql=(
            "SELECT s.Name\nFROM Studenten s\n"
            "JOIN hoeren h ON s.MatrNr = h.MatrNr\n"
            f"JOIN Vorlesungen v ON h.VorlNr = v.VorlNr\nWHERE v.Titel = {_q(a)}\n"
            "  AND NOT EXISTS (\n    SELECT * FROM hoeren h2\n    JOIN Vorlesungen v2 ON h2.VorlNr = v2.VorlNr\n"
            f"    WHERE h2.MatrNr = s.MatrNr AND v2.Titel = {_q(b)}\n  );"
        ),
        ordered=False,
        hint="EXCEPT oder NOT EXISTS.",
    )


def t_all_lectures_of_prof(rng, data):
    candidates = [
        (p, n) for p, n in _profs_with_lectures(data, min_count=2)
        if _hears_all(data, [v for v, _, _, g in data["Vorlesungen"] if g == p])
    ]
    if not candidates:
        return None
    _, name = rng.choice(candidates)
    return dict(
        prompt=f"Gib die **Namen** aller Studenten aus, die **alle** Vorlesungen von Professor/in {name} hören.",
        sql=(
            "SELECT s.Name\nFROM Studenten s\nWHERE NOT EXISTS (\n"
            "    SELECT * FROM Vorlesungen v\n    JOIN Professoren p ON v.gelesenVon = p.PersNr\n"
            f"    WHERE p.Name = {_q(name)}\n"
            "      AND NOT EXISTS (SELECT * FROM hoeren h WHERE h.MatrNr = s.MatrNr AND h.VorlNr = v.VorlNr)\n);"
        ),
        ordered=False,
        hint="Allquantor = doppeltes NOT EXISTS: Es gibt keine Vorlesung von P, die der Student nicht hört. Alternativ: COUNT vergleichen.",
    )


def t_all_lectures_sws(rng, data):
    sws_values = sorted({sws for _, _, sws, _ in data["Vorlesungen"]})
    candidates = [s for s in sws_values if _hears_all(data, [v for v, _, w, _ in data["Vorlesungen"] if w == s])]
    if not candidates:
        return None
    s = rng.choice(candidates)
    return dict(
        prompt=f"Gib die **Namen** aller Studenten aus, die **alle** Vorlesungen mit {s} SWS hören.",
        sql=(
            "SELECT s.Name\nFROM Studenten s\nWHERE NOT EXISTS (\n"
            f"    SELECT * FROM Vorlesungen v\n    WHERE v.SWS = {s}\n"
            "      AND NOT EXISTS (SELECT * FROM hoeren h WHERE h.MatrNr = s.MatrNr AND h.VorlNr = v.VorlNr)\n);"
        ),
        ordered=False,
        hint="Doppeltes NOT EXISTS (Division).",
    )


def t_profs_lecture_count_left(rng, data):
    return dict(
        prompt=(
            "Gib für **alle** Professoren den **Namen** und die **Anzahl ihrer Vorlesungen** aus — "
            "auch Professoren ohne Vorlesung (dann 0). Sortiere nach Name."
        ),
        sql=(
            "SELECT p.Name, COUNT(v.VorlNr)\nFROM Professoren p\n"
            "LEFT JOIN Vorlesungen v ON v.gelesenVon = p.PersNr\n"
            "GROUP BY p.PersNr, p.Name\nORDER BY p.Name;"
        ),
        ordered=True,
        hint="LEFT OUTER JOIN und COUNT(v.VorlNr) statt COUNT(*), damit NULLs nicht mitgezählt werden.",
    )


def t_people_union(rng, data):
    return dict(
        prompt="Gib **PersNr** und **Name** aller Angestellten aus — also aller Professoren **und** aller Assistenten in einer Ergebnistabelle.",
        sql="SELECT PersNr, Name FROM Professoren\nUNION\nSELECT PersNr, Name FROM Assistenten;",
        ordered=False,
        hint="UNION zweier SELECTs mit gleicher Spaltenanzahl.",
    )


def t_transitive_prereqs(rng, data):
    titel = rng.choice(_lectures_with_prereq(data))
    return dict(
        prompt=f"Gib die **Titel** aller direkten **und indirekten** Voraussetzungen der Vorlesung „{titel}“ aus (jeden Titel nur einmal).",
        sql=(
            "WITH RECURSIVE vor(VorlNr) AS (\n"
            "    SELECT r.Vorgaenger FROM voraussetzen r\n"
            f"    JOIN Vorlesungen v ON r.Nachfolger = v.VorlNr WHERE v.Titel = {_q(titel)}\n"
            "  UNION\n"
            "    SELECT r.Vorgaenger FROM voraussetzen r JOIN vor ON r.Nachfolger = vor.VorlNr\n)\n"
            "SELECT v.Titel\nFROM vor JOIN Vorlesungen v ON vor.VorlNr = v.VorlNr;"
        ),
        ordered=False,
        hint="Rekursive CTE: WITH RECURSIVE … UNION … (transitive Hülle von voraussetzen).",
    )


# topic key -> (label, templates)
TOPICS: dict[str, tuple[str, list]] = {
    "selection": ("Selektion & Sortierung", [
        t_semester_min, t_semester_between_sorted, t_lectures_sws,
        t_profs_rang_sorted, t_name_like, t_title_contains,
    ]),
    "join": ("Joins", [
        t_lectures_of_prof, t_students_of_lecture, t_students_of_prof,
        t_assistants_boss, t_direct_prereqs, t_exams_good,
    ]),
    "aggregation": ("Aggregation, GROUP BY, HAVING", [
        t_count_per_semester, t_sws_per_prof, t_listeners_having,
        t_avg_grade_per_student, t_avg_semester, t_students_many_lectures,
    ]),
    "subquery": ("Unteranfragen", [
        t_above_avg_semester, t_max_sws, t_students_no_lectures,
        t_profs_no_lectures, t_lecture_a_not_b,
    ]),
    "division": ("Allquantor (NOT EXISTS)", [t_all_lectures_of_prof, t_all_lectures_sws]),
    "outer-set": ("Outer Join & Mengen", [t_profs_lecture_count_left, t_people_union]),
    "recursion": ("Rekursion (WITH RECURSIVE)", [t_transitive_prereqs]),
}
