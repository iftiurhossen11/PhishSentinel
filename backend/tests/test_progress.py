import sqlite3

import pytest

from backend.modules.progress import ProgressStore


def test_database_connection_is_closed_after_use(tmp_path):
    store = ProgressStore(tmp_path / "progress.db")
    with store._connect() as connection:
        connection.execute("SELECT 1")

    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")
