import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

import pytest

from l0l1.services.pattern_store import PatternStore


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(PatternStore, "_instance", None)
    return PatternStore(str(tmp_path / "patterns.db"))


def test_empty_stats(store):
    stats = store.get_stats()
    assert stats["total_queries"] == 0
    assert stats["avg_execution_time"] == 0.0
    assert stats["most_successful"] is None
    assert stats["recent_activity"] == 0


def test_workspace_stats_and_most_successful_preview(store):
    short = "a" * 100
    long = "b" * 101
    store.save_pattern(short, "w1", execution_time=2)
    for _ in range(2):
        store.save_pattern(long, "w2", execution_time=4)

    first = store.get_stats("w1")
    assert first["total_queries"] == first["recent_activity"] == 1
    assert first["avg_execution_time"] == 2
    assert first["most_successful"] == {"query": short, "success_count": 1}

    combined = store.get_stats()
    assert combined["total_queries"] == combined["recent_activity"] == 2
    assert combined["avg_execution_time"] == 3
    assert combined["most_successful"] == {"query": long[:100] + "...", "success_count": 2}


def test_old_pattern_counts_toward_total_but_not_recent_activity(store):
    store.save_pattern("old", "w1")
    store.save_pattern("current", "w2")
    old = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=8)
    with closing(sqlite3.connect(store.db_path)) as db:
        db.execute("UPDATE patterns SET last_used = ? WHERE query = 'old'", (old.isoformat(),))
        db.commit()

    assert store.get_stats("w1")["recent_activity"] == 0
    assert store.get_stats()["total_queries"] == 2
    assert store.get_stats()["recent_activity"] == 1
