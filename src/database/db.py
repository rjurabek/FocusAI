import json
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path


class FocusDatabase:
    """Stores locally estimated work sessions and daily history."""

    def __init__(self, db_path=None):
        if db_path is None:
            data_root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FocusAI"
            data_root.mkdir(parents=True, exist_ok=True)
            db_path = data_root / "focusai.db"
        self.db_path = str(db_path)
        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _initialize(self):
        with self._connect() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_date TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT NOT NULL,
                    work_seconds REAL NOT NULL DEFAULT 0,
                    activity_totals TEXT NOT NULL DEFAULT '{}'
                )
            """)
            con.execute("""
                CREATE INDEX IF NOT EXISTS idx_sessions_date
                ON sessions(session_date)
            """)
            # Remove the obsolete weekly schedule table from earlier builds.
            con.execute("DROP TABLE IF EXISTS practice_goals")

    def save_session(self, work_seconds, activity_totals, started_at=None, ended_at=None):
        ended = ended_at or datetime.now().astimezone()
        started = started_at or ended
        with self._connect() as con:
            con.execute(
                """INSERT INTO sessions
                   (session_date, started_at, ended_at, work_seconds, activity_totals)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    started.date().isoformat(),
                    started.isoformat(),
                    ended.isoformat(),
                    max(0.0, float(work_seconds)),
                    json.dumps(activity_totals),
                ),
            )

    def get_daily_summary(self, day=None):
        day = (day or date.today()).isoformat()
        with self._connect() as con:
            row = con.execute(
                """SELECT COALESCE(SUM(work_seconds), 0), COUNT(*)
                   FROM sessions WHERE session_date = ?""",
                (day,),
            ).fetchone()
        return {"work_seconds": float(row[0]), "sessions": int(row[1])}

    def get_history(self):
        """Return one row per date, newest first, preserving saved sessions."""
        with self._connect() as con:
            rows = con.execute(
                """SELECT session_date, COALESCE(SUM(work_seconds), 0), COUNT(*)
                   FROM sessions
                   GROUP BY session_date
                   ORDER BY session_date DESC"""
            ).fetchall()
        return [
            {"date": row[0], "work_seconds": float(row[1]), "sessions": int(row[2])}
            for row in rows
        ]
