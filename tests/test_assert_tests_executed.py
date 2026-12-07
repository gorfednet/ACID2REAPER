"""Tests for scripts/assert_tests_executed.py, the CI executed-test floor."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "assert_tests_executed.py"
_spec = importlib.util.spec_from_file_location("assert_tests_executed", _SCRIPT)
floor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(floor)


def _report(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "junit.xml"
    path.write_text(f'<?xml version="1.0"?><testsuites><testsuite>{body}</testsuite></testsuites>')
    return path


def test_counts_only_passed_cases(tmp_path):
    report = _report(
        tmp_path,
        '<testcase name="a"/><testcase name="b"/>'
        '<testcase name="c"><skipped/></testcase>'
        '<testcase name="d"><failure/></testcase>'
        '<testcase name="e"><error/></testcase>',
    )
    assert floor.count_passed(report) == 2


def test_meets_floor_exactly(tmp_path):
    report = _report(tmp_path, '<testcase name="a"/><testcase name="b"/>')
    assert floor.main([str(report), "--min", "2"]) == 0


def test_below_floor_fails(tmp_path, capsys):
    report = _report(tmp_path, '<testcase name="a"/><testcase name="b"><skipped/></testcase>')
    assert floor.main([str(report), "--min", "2"]) == 1
    assert "1 tests passed, floor is 2" in capsys.readouterr().err


def test_missing_report_fails(tmp_path):
    assert floor.main([str(tmp_path / "nope.xml"), "--min", "1"]) == 1


def test_empty_report_fails(tmp_path):
    assert floor.main([str(_report(tmp_path, "")), "--min", "1"]) == 1


def test_malformed_report_fails(tmp_path):
    path = tmp_path / "junit.xml"
    path.write_text("<testsuites><testsuite>")
    assert floor.main([str(path), "--min", "1"]) == 1


def test_zero_floor_rejected(tmp_path):
    report = _report(tmp_path, '<testcase name="a"/>')
    assert floor.main([str(report), "--min", "0"]) == 1


def test_count_raises_on_empty(tmp_path):
    with pytest.raises(ValueError):
        floor.count_passed(_report(tmp_path, ""))
