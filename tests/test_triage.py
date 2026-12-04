"""Unit tests for the NOC alarm triage engine (stdlib unittest only)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from knowledge_base import ALARM_TYPES  # noqa: E402
from triage import Alarm, sort_by_severity, triage_alarm  # noqa: E402


class TestRainFade(unittest.TestCase):
    def test_rain_fade_detected_from_text_and_telemetry(self):
        alarm = Alarm(
            text="Heavy rain at site, rain fade in progress, Es/No falling rapidly",
            source="ANT-2 / RX chain",
            telemetry={"es_no_db": 4.2, "rain_rate_mm_h": 38.0},
        )
        result = triage_alarm(alarm)
        self.assertEqual(result.matched_id, "rain_fade")
        self.assertEqual(result.severity, "Major")
        self.assertTrue(result.probable_causes)
        self.assertIn("rain", result.first_action.lower() +
                      " ".join(result.probable_causes).lower())


class TestHpaFault(unittest.TestCase):
    def test_hpa_fault_classified_critical(self):
        alarm = Alarm(
            text="HPA fault: high power amplifier failed, uplink carrier lost",
            source="ANT-1 / HPA-1",
            telemetry={"tx_power_dbw": 0.0},
        )
        result = triage_alarm(alarm)
        self.assertEqual(result.matched_id, "hpa_fault")
        self.assertEqual(result.severity, "Critical")
        self.assertGreater(result.confidence, 0.3)
        self.assertTrue(result.escalation)


class TestUnknownAlarmFallback(unittest.TestCase):
    def test_unknown_alarm_falls_back_gracefully(self):
        alarm = Alarm(
            text="Office printer on floor 3 is out of toner",
            source="IT helpdesk",
        )
        result = triage_alarm(alarm)
        self.assertIsNone(result.matched_id)
        self.assertEqual(result.alarm_name, "Unclassified Alarm")
        self.assertEqual(result.severity, "Warning")
        self.assertEqual(result.confidence, 0.0)
        # Fallback must still give the operator something safe to do.
        self.assertTrue(result.first_action)
        self.assertTrue(result.escalation)


class TestKnowledgeBaseAndSorting(unittest.TestCase):
    def test_knowledge_base_has_at_least_15_alarm_types(self):
        self.assertGreaterEqual(len(ALARM_TYPES), 15)

    def test_results_sort_critical_first(self):
        alarms = [
            Alarm(text="High temperature alarm in equipment room, HVAC failure",
                  telemetry={"room_temp_c": 34.0}),
            Alarm(text="HPA fault, high power amplifier failed"),
            Alarm(text="Heavy rain, rain fade, Es/No falling",
                  telemetry={"rain_rate_mm_h": 30.0}),
        ]
        results = sort_by_severity([triage_alarm(a) for a in alarms])
        self.assertEqual(results[0].severity, "Critical")
        self.assertEqual(results[-1].severity, "Minor")


if __name__ == "__main__":
    unittest.main()
