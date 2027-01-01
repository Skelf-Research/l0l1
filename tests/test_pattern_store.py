from l0l1.services.pattern_store import PatternStore


def test_stores_are_isolated_by_resolved_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first = PatternStore("a.db")
    second = PatternStore("b.db")
    assert first is PatternStore(str(tmp_path / "a.db"))
    assert first is not second
    assert first.db_path != second.db_path
    assert (tmp_path / "a.db").is_file()
    assert (tmp_path / "b.db").is_file()

    saved = first.save_pattern("SELECT 1", "demo")
    assert first.get_pattern(saved["id"]) is not None
    assert second.get_pattern(saved["id"]) is None
