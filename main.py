#!/usr/bin/env python3
"""CLI: load sample alarms, triage them, print a severity-sorted report.

Usage:
    python3 main.py [--file examples/sample_alarms.json]

Each alarm in the JSON file is an object:
    {"source": "ANT-1 / HPA-1", "text": "HPA fault ...", "telemetry": {...}}
``source`` and ``telemetry`` are optional.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from triage import Alarm, sort_by_severity, triage_alarm  # noqa: E402

LINE = "=" * 78


def load_alarms(path: str) -> list[Alarm]:
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    alarms = []
    for item in raw:
        alarms.append(
            Alarm(
                text=item["text"],
                source=item.get("source", "unknown"),
                telemetry=item.get("telemetry", {}),
            )
        )
    return alarms


def format_report(results) -> str:
    counts = {"Critical": 0, "Major": 0, "Minor": 0, "Warning": 0}
    for r in results:
        counts[r.severity] = counts.get(r.severity, 0) + 1

    out = [LINE, "  SATELLITE NOC - ALARM TRIAGE REPORT", LINE]
    out.append(
        "  Alarms triaged: {total}   Critical: {Critical}   Major: {Major}   "
        "Minor: {Minor}   Warning: {Warning}".format(total=len(results), **counts)
    )
    out.append(LINE)

    for i, r in enumerate(results, start=1):
        out.append("")
        out.append(f"[{i}] [{r.severity.upper()}] {r.alarm_name}")
        out.append(f"    Source     : {r.alarm.source}")
        out.append(f"    Alarm      : {r.alarm.text}")
        if r.alarm.telemetry:
            tel = ", ".join(f"{k}={v}" for k, v in r.alarm.telemetry.items())
            out.append(f"    Telemetry  : {tel}")
        out.append(f"    Confidence : {r.confidence:.0%}")
        out.append("    Probable causes:")
        for cause in r.probable_causes:
            out.append(f"      - {cause}")
        out.append(f"    First action: {r.first_action}")
        out.append(f"    Escalation  : {r.escalation}")

    out.append("")
    out.append(LINE)
    return "\n".join(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="AI-assisted NOC alarm triage")
    default_file = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "examples", "sample_alarms.json"
    )
    parser.add_argument("--file", default=default_file,
                        help="JSON file of alarms to triage (default: examples/sample_alarms.json)")
    args = parser.parse_args(argv)

    alarms = load_alarms(args.file)
    results = sort_by_severity([triage_alarm(a) for a in alarms])
    print(format_report(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
