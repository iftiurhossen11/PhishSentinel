from contextlib import closing, contextmanager
import sqlite3
from pathlib import Path


class ProgressStore:
    def __init__(self, db_path=None):
        if db_path is None:
            db_path = Path(__file__).resolve().parent.parent / "data" / "phishsentinel.db"
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _connect(self):
        with closing(sqlite3.connect(self.db_path)) as connection:
            connection.row_factory = sqlite3.Row
            with connection:
                yield connection

    def _init_db(self):
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    scenario_id TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    score INTEGER,
                    category_counts TEXT NOT NULL
                )
                """
            )

    def save(self, session_id, scenario_id, difficulty, timestamp, score, category_counts):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO sessions
                (id, scenario_id, difficulty, timestamp, score, category_counts)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, scenario_id, difficulty, timestamp, score, category_counts),
            )

    def progress(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT scenario_id, difficulty, timestamp, score, category_counts FROM sessions "
                "ORDER BY timestamp DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def summary(self):
        rows = self.progress()
        scored = [row["score"] for row in rows if row["score"] is not None]
        by_scenario = {}
        for row in rows:
            scenario_id = row["scenario_id"]
            item = by_scenario.setdefault(
                scenario_id,
                {"sessions": 0, "scored_sessions": 0, "scores": []},
            )
            item["sessions"] += 1
            if row["score"] is not None:
                item["scored_sessions"] += 1
                item["scores"].append(row["score"])

        scenario_summary = {}
        for scenario_id, item in by_scenario.items():
            scores = item["scores"]
            scenario_summary[scenario_id] = {
                "sessions": item["sessions"],
                "scored_sessions": item["scored_sessions"],
                "average_score": round(sum(scores) / len(scores), 1) if scores else None,
                "best_score": max(scores) if scores else None,
            }

        return {
            "total_sessions": len(rows),
            "scored_sessions": len(scored),
            "incomplete_sessions": len(rows) - len(scored),
            "average_score": round(sum(scored) / len(scored), 1) if scored else None,
            "best_score": max(scored) if scored else None,
            "by_scenario": scenario_summary,
        }

    def reset(self):
        with self._connect() as connection:
            connection.execute("DELETE FROM sessions")
