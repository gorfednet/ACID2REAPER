#!/usr/bin/env python3
"""
Fail unless pytest's junit report shows at least N tests that really ran.

A skipped test is not an executed test: env-gated skips (see tests/conftest.py) and a
mis-selected run both exit 0 with fewer tests than intended. Passed testcases only;
skipped, failed and errored ones don't count. A missing, unreadable or empty report
fails too.

Usage: python scripts/assert_tests_executed.py REPORT.xml --min N
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NOT_PASSED = ("skipped", "failure", "error")


def count_passed(report: Path) -> int:
    """Count testcases in a junit xml file that carry no skipped/failure/error child."""
    try:
        root = ET.parse(report).getroot()
    except (OSError, ET.ParseError) as exc:
        raise ValueError(f"cannot read junit report {report}: {exc}") from exc
    cases = list(root.iter("testcase"))
    if not cases:
        raise ValueError(f"junit report {report} has no testcases")
    return sum(1 for case in cases if not any(case.find(tag) is not None for tag in NOT_PASSED))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--min", type=int, required=True, dest="minimum")
    args = parser.parse_args(argv)
    if args.minimum < 1:
        print("assert_tests_executed: --min must be at least 1", file=sys.stderr)
        return 1
    try:
        passed = count_passed(args.report)
    except ValueError as exc:
        print(f"assert_tests_executed: {exc}", file=sys.stderr)
        return 1
    if passed < args.minimum:
        print(
            f"assert_tests_executed: {passed} tests passed, floor is {args.minimum}",
            file=sys.stderr,
        )
        return 1
    print(f"assert_tests_executed: {passed} tests passed, floor {args.minimum}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
