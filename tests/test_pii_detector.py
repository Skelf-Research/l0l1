"""Tests for PII detection and anonymization (no spaCy model needed)."""

from types import SimpleNamespace

import pytest

from l0l1.core.config import Settings
from l0l1.services import pii_detector as pii_module
from l0l1.services.pii_detector import PIIDetector, _merge_overlapping, _presidio_entities


class FakeAnalyzer:
    def __init__(self, results):
        self.results = results
        self.entities = None

    def analyze(self, text, entities, language):
        self.entities = entities
        return [SimpleNamespace(entity_type=t, start=s, end=e, score=c) for t, s, e, c in self.results]


def make_detector(results):
    detector = PIIDetector.__new__(PIIDetector)
    detector.analyzer = FakeAnalyzer(results)
    detector.sql_patterns = {}
    return detector


def test_default_entities_use_presidio_ssn_name():
    assert "US_SSN" in Settings().pii_entities
    assert "SSN" not in Settings().pii_entities


def test_legacy_ssn_setting_is_mapped_to_us_ssn():
    assert _presidio_entities(["PERSON", "SSN", "US_SSN"]) == ["PERSON", "US_SSN"]


def test_analyzer_receives_us_ssn(monkeypatch):
    monkeypatch.setattr(pii_module.settings, "pii_entities", ["SSN", "EMAIL_ADDRESS"])
    detector = make_detector([])
    detector.detect_pii("SELECT 1")
    assert detector.analyzer.entities == ["US_SSN", "EMAIL_ADDRESS"]


def test_us_ssn_is_replaced():
    query = "SELECT * FROM t WHERE ssn = '123-45-6789'"
    start = query.index("123")
    detector = make_detector([("US_SSN", start, start + 11, 0.85)])
    anonymized, changes = detector.anonymize_sql(query)
    assert "123-45-6789" not in anonymized
    assert "'XXX-XX-XXXX'" in anonymized
    assert changes[0]["entity_type"] == "US_SSN"


def test_overlapping_spans_are_fully_removed():
    query = "SELECT * FROM users WHERE contact = 'John Smith john.smith@example.com'"
    name_start = query.index("John")
    email_start = query.index("john.smith@")
    email_end = email_start + len("john.smith@example.com")
    detector = make_detector(
        [
            ("PERSON", name_start, name_start + len("John Smith john.smith"), 0.6),
            ("EMAIL_ADDRESS", email_start, email_end, 1.0),
        ]
    )
    anonymized, changes = detector.anonymize_sql(query)
    assert "john.smith" not in anonymized.lower()
    assert "Smith" not in anonymized
    assert len(changes) == 1
    assert changes[0]["entity_type"] == "EMAIL_ADDRESS"
    assert anonymized.startswith("SELECT * FROM users WHERE contact = '")


def test_nested_regex_match_is_not_duplicated():
    query = "SELECT * FROM t WHERE ip = '10.20.30.40'"
    start = query.index("10.20")
    detector = make_detector([("IP_ADDRESS", start + 3, start + 8, 0.7)])
    detector.sql_patterns = {"IP_ADDRESS_REGEX": r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b"}
    findings = detector.detect_pii(query)
    assert len(findings) == 1


@pytest.mark.parametrize(
    "findings,expected",
    [
        ([], []),
        (
            [
                {"entity_type": "A", "start": 0, "end": 5, "confidence": 0.5},
                {"entity_type": "B", "start": 3, "end": 9, "confidence": 0.9},
                {"entity_type": "C", "start": 20, "end": 25, "confidence": 0.9},
            ],
            [("B", 0, 9), ("C", 20, 25)],
        ),
        (
            [
                {"entity_type": "OUTER", "start": 0, "end": 10, "confidence": 0.9},
                {"entity_type": "INNER", "start": 2, "end": 4, "confidence": 0.9},
            ],
            [("OUTER", 0, 10)],
        ),
        (
            [
                {"entity_type": "A", "start": 0, "end": 5, "confidence": 0.9},
                {"entity_type": "B", "start": 5, "end": 9, "confidence": 0.9},
            ],
            [("A", 0, 5), ("B", 5, 9)],
        ),
    ],
)
def test_merge_overlapping(findings, expected):
    merged = _merge_overlapping(findings)
    assert [(f["entity_type"], f["start"], f["end"]) for f in merged] == expected
