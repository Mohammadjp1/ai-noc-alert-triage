"""Triage engine: matches an alarm against the NOC knowledge base.

This is a transparent scoring / knowledge engine - no machine learning model,
no external APIs, no network calls. Every decision can be explained: an alarm
type scores points for each keyword found in the alarm text (weighted by
keyword length, so specific phrases beat generic ones), plus a bonus when
numeric telemetry agrees with the alarm type's expected thresholds. The
highest-scoring type wins; if nothing scores, the alarm falls back to a safe
"unclassified" result that tells the operator to gather basic facts first.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from knowledge_base import ALARM_TYPES, SEVERITY_ORDER

# Minimum score for a match to be treated as a confident classification.
CONFIDENCE_THRESHOLD = 2.0


@dataclass
class Alarm:
    """An incoming alarm: free text plus optional numeric telemetry."""

    text: str
    source: str = "unknown"
    telemetry: dict = field(default_factory=dict)


@dataclass
class TriageResult:
    alarm: Alarm
    matched_id: str | None
    alarm_name: str
    severity: str
    confidence: float          # 0.0 - 1.0, share of the winning score
    probable_causes: list
    first_action: str
    escalation: str
    matched_keywords: list = field(default_factory=list)


def _keyword_score(text: str, keyword: str) -> float:
    """Score one keyword against the alarm text.

    Whole-phrase matches count; longer (more specific) keywords score more.
    """
    pattern = r"\b" + re.escape(keyword) + r"\b"
    if re.search(pattern, text):
        # Base point + bonus for specificity (multi-word / long phrases).
        return 1.0 + 0.25 * (len(keyword.split()) - 1) + min(len(keyword), 20) / 100.0
    return 0.0


def _telemetry_bonus(alarm_type: dict, telemetry: dict) -> float:
    """Bonus points when telemetry agrees with the alarm type's hints."""
    bonus = 0.0
    for metric, (direction, threshold) in alarm_type.get("telemetry", {}).items():
        if metric not in telemetry:
            continue
        value = telemetry[metric]
        if direction == "below" and value < threshold:
            bonus += 1.5
        elif direction == "above" and value > threshold:
            bonus += 1.5
    return bonus


def triage_alarm(alarm: Alarm) -> TriageResult:
    """Classify one alarm and return a full triage result."""
    text = alarm.text.lower()
    scored = []
    for alarm_type in ALARM_TYPES:
        score = 0.0
        hits = []
        for keyword in alarm_type["keywords"]:
            points = _keyword_score(text, keyword)
            if points:
                score += points
                hits.append(keyword)
        score += _telemetry_bonus(alarm_type, alarm.telemetry)
        if score > 0:
            scored.append((score, alarm_type, hits))

    if not scored:
        return _fallback_result(alarm)

    scored.sort(key=lambda item: item[0], reverse=True)
    best_score, best_type, best_hits = scored[0]
    total = sum(item[0] for item in scored)
    confidence = best_score / total if total else 0.0

    if best_score < CONFIDENCE_THRESHOLD and len(best_hits) < 1:
        return _fallback_result(alarm)

    return TriageResult(
        alarm=alarm,
        matched_id=best_type["id"],
        alarm_name=best_type["name"],
        severity=best_type["severity"],
        confidence=round(confidence, 2),
        probable_causes=list(best_type["causes"]),
        first_action=best_type["first_action"],
        escalation=best_type["escalation"],
        matched_keywords=best_hits,
    )


def _fallback_result(alarm: Alarm) -> TriageResult:
    """Safe result for an alarm the knowledge base does not recognise."""
    return TriageResult(
        alarm=alarm,
        matched_id=None,
        alarm_name="Unclassified Alarm",
        severity="Warning",
        confidence=0.0,
        probable_causes=[
            "Alarm type not in the knowledge base - cause unknown",
            "Possible new failure mode or a monitoring / sensor fault",
        ],
        first_action=(
            "Acknowledge the alarm, record the exact alarm text, source device and "
            "timestamp, check whether any service is impacted, and gather basic "
            "telemetry (levels, status pages, recent changes) before acting."
        ),
        escalation=(
            "If any customer service is impacted, escalate to the duty NOC "
            "supervisor immediately; otherwise log for review and add the alarm "
            "type to the knowledge base once the root cause is known."
        ),
        matched_keywords=[],
    )


def sort_by_severity(results: list[TriageResult]) -> list[TriageResult]:
    """Sort triage results worst-severity first, then by confidence."""
    return sorted(
        results,
        key=lambda r: (SEVERITY_ORDER.get(r.severity, 99), -r.confidence),
    )
