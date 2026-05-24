# -*- coding: utf-8 -*-
"""
Database Service
=================
SQLite Datenbank für Verbrauchsdaten.
"""

import csv
import os
import sqlite3
from contextlib import contextmanager

from app.core.config import CSV_PATH, DB_PATH
from app.core.logging import setup_logger

log = setup_logger("database")

COLUMNS = [
    "Tagstrom",
    "Nachtstrom",
    "Photovoltaik",
    "Strombezug",
    "Einspeisung",
    "Gas",
    "Wasser",
    "Warmwasser",
]


def _parse_float(val):
    try:
        return float(val.replace(".", "").replace(",", "."))
    except (ValueError, AttributeError):
        return 0.0


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS verbrauch (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                jahr INTEGER,
                monat INTEGER,
                Tagstrom REAL, Nachtstrom REAL, Photovoltaik REAL,
                Strombezug REAL, Einspeisung REAL, Gas REAL,
                Wasser REAL, Warmwasser REAL,
                UNIQUE(jahr, monat)
            )
        """)


def _upsert_rows(conn, reader) -> tuple[int, int]:
    """INSERT or UPDATE rows. Returns (inserted, updated)."""
    inserted = updated = 0
    for row in reader:
        vals = [_parse_float(row[c]) for c in COLUMNS]
        if all(v == 0.0 for v in vals):
            continue
        jahr, monat = int(row["jahr"]), int(row["monat"])
        existing = conn.execute("SELECT id FROM verbrauch WHERE jahr=? AND monat=?", (jahr, monat)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE verbrauch SET timestamp=?,
                    Tagstrom=?, Nachtstrom=?, Photovoltaik=?, Strombezug=?,
                    Einspeisung=?, Gas=?, Wasser=?, Warmwasser=?
                WHERE jahr=? AND monat=?
            """,
                [row["timestamp"]] + vals + [jahr, monat],
            )
            updated += 1
        else:
            conn.execute(
                """
                INSERT INTO verbrauch
                (timestamp, jahr, monat, Tagstrom, Nachtstrom, Photovoltaik, Strombezug, Einspeisung, Gas, Wasser, Warmwasser)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
                [row["timestamp"], jahr, monat] + vals,
            )
            inserted += 1
    return inserted, updated


def import_csv():
    init_db()
    if not os.path.exists(CSV_PATH):
        log.warning(f"CSV nicht gefunden: {CSV_PATH}")
        return
    log.info(f"Importiere Hauptdatei: {CSV_PATH}")
    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        with get_conn() as conn:
            inserted, updated = _upsert_rows(conn, reader)
    log.info(f"Hauptimport abgeschlossen: {inserted} neu, {updated} aktualisiert")


def import_csv_file(path: str) -> dict:
    """Importiert eine einzelne CSV-Datei aus dem Import-Ordner."""
    init_db()
    log.info(f"Importiere Datei: {path}")
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        with get_conn() as conn:
            inserted, updated = _upsert_rows(conn, reader)
    log.info(f"Import {os.path.basename(path)}: {inserted} neu, {updated} aktualisiert")
    return {"file": os.path.basename(path), "inserted": inserted, "updated": updated}


def get_months(jahr):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM verbrauch WHERE jahr=? ORDER BY monat", (jahr,)).fetchall()
    return [dict(r) for r in rows]


def get_months_range(from_y, from_m, to_y, to_m):
    """Monatsdaten im Zeitraum von YYYY-MM bis YYYY-MM."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT * FROM verbrauch
            WHERE (jahr * 100 + monat) BETWEEN ? AND ?
            ORDER BY jahr, monat
        """,
            (from_y * 100 + from_m, to_y * 100 + to_m),
        ).fetchall()
    return [dict(r) for r in rows]


def get_year_summary(jahr):
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT jahr,
                SUM(Tagstrom) as Tagstrom, SUM(Nachtstrom) as Nachtstrom,
                SUM(Photovoltaik) as Photovoltaik, SUM(Strombezug) as Strombezug,
                SUM(Einspeisung) as Einspeisung, SUM(Gas) as Gas,
                SUM(Wasser) as Wasser, SUM(Warmwasser) as Warmwasser
            FROM verbrauch WHERE jahr=?
        """,
            (jahr,),
        ).fetchone()
    return dict(row) if row else {}


def get_all_years():
    with get_conn() as conn:
        rows = conn.execute("SELECT DISTINCT jahr FROM verbrauch ORDER BY jahr").fetchall()
    return [r["jahr"] for r in rows]


def get_yearly_comparison():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT jahr,
                SUM(Tagstrom)+SUM(Nachtstrom) as Strom,
                SUM(Photovoltaik) as PV,
                SUM(Einspeisung) as Einspeisung,
                SUM(Gas) as Gas,
                SUM(Wasser) as Wasser,
                SUM(Warmwasser) as Warmwasser
            FROM verbrauch GROUP BY jahr ORDER BY jahr
        """).fetchall()
    return [dict(r) for r in rows]


def get_two_years(jahr):
    """Liefert Monatsdaten für jahr und jahr-1 zum Vergleich."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM verbrauch WHERE jahr IN (?,?) ORDER BY jahr, monat", (jahr - 1, jahr)
        ).fetchall()
    result = {str(jahr): {}, str(jahr - 1): {}}
    for r in rows:
        result[str(r["jahr"])][str(r["monat"])] = dict(r)
    return result


def get_seasonal_averages(exclude_jahr: int) -> dict:
    """Durchschnitt pro Monat über alle Jahre außer exclude_jahr."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT monat,
                AVG(Strombezug) as Strombezug, AVG(Photovoltaik) as Photovoltaik,
                AVG(Einspeisung) as Einspeisung, AVG(Gas) as Gas,
                AVG(Wasser) as Wasser, AVG(Warmwasser) as Warmwasser
            FROM verbrauch WHERE jahr != ?
            GROUP BY monat ORDER BY monat
        """,
            (exclude_jahr,),
        ).fetchall()
    return {r["monat"]: dict(r) for r in rows}


def get_latest_month():
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM verbrauch ORDER BY jahr DESC, monat DESC LIMIT 1").fetchone()
    return dict(row) if row else {}
