"""Tests for the app-export reader and the `import` command.

Fixtures are hand-written examples of the file format. They are not measurements.
"""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from caso_bench.__main__ import main
from caso_bench.export import check_scenario_hash, parse_export
from caso_bench.parsers import ParseError

SCENARIO = Path(__file__).resolve().parent.parent / "scenarios" / "standard_session_v1.json"
SCENARIO_SHA = __import__("hashlib").sha256(SCENARIO.read_bytes()).hexdigest()


def fixture(**overrides):
    data = {
        "format": "caso-bench-session",
        "format_version": 1,
        "app": {"package": "dev.imaginarium.sample", "version_name": "0.1.0", "version_code": 1,
                "build_type": "debug", "git_commit": "abc123def456"},
        "device": {"model": "FIXTURE-PHONE", "android": "14", "sdk": 34, "chip": "fixture-chip", "ram_gb": 8.0},
        "scenario": {"id": "standard_session_v1", "sha256": SCENARIO_SHA, "duration_s": 1800},
        "started_utc": "2026-12-01T10:00:00Z",
        "duration_s": 60.0,
        "completed": True,
        "protocol": {"battery_start_pct": 86, "charging_at_start": False, "deviations": []},
        "samples": [
            {"t_s": 0.0, "pss_kb": 300000, "battery_pct": 86, "temp_c": 30.1, "charging": False},
            {"t_s": 30.0, "pss_kb": 320000, "battery_pct": 85, "temp_c": 31.0, "charging": False},
        ],
        "markers": [
            {"t_s": 5.0, "event": "end_of_speech", "turn": 1},
            {"t_s": 5.8, "event": "first_audio", "turn": 1},
            {"t_s": 20.0, "event": "end_of_speech", "turn": 2},
            {"t_s": 21.2, "event": "first_audio", "turn": 2},
        ],
    }
    data.update(overrides)
    return data


class ExportReaderTests(unittest.TestCase):
    def test_parses_and_pairs_latencies(self):
        imported = parse_export(fixture())
        self.assertEqual(imported.meta["source"], "app_self_report")
        self.assertEqual(imported.meta["device_model"], "FIXTURE-PHONE")
        self.assertEqual([t.turn for t in imported.result.latencies], [1, 2])
        self.assertAlmostEqual(imported.result.latencies[0].latency_ms, 800.0)
        self.assertEqual(imported.problems, [])

    def test_wrong_format_and_version_rejected(self):
        with self.assertRaises(ParseError):
            parse_export(fixture(format="other"))
        with self.assertRaises(ParseError):
            parse_export(fixture(format_version=2))

    def test_missing_and_mistyped_fields_rejected(self):
        bad = copy.deepcopy(fixture())
        del bad["device"]["ram_gb"]
        with self.assertRaises(ParseError):
            parse_export(bad)
        bad = fixture()
        bad["completed"] = "yes"
        with self.assertRaises(ParseError):
            parse_export(bad)
        bad = fixture()
        bad["samples"][0]["pss_kb"] = True  # bool must not pass as int
        with self.assertRaises(ParseError):
            parse_export(bad)

    def test_start_battery_outside_protocol_is_a_problem(self):
        data = fixture()
        data["protocol"]["battery_start_pct"] = 95
        self.assertEqual(len(parse_export(data).problems), 1)
        data["protocol"]["charging_at_start"] = True
        data["protocol"]["battery_start_pct"] = 85
        self.assertEqual(len(parse_export(data).problems), 1)

    def test_scenario_hash_must_match(self):
        imported = parse_export(fixture())
        check_scenario_hash(imported, SCENARIO_SHA)
        with self.assertRaises(ParseError):
            check_scenario_hash(imported, "0" * 64)


class ImportCommandTests(unittest.TestCase):
    def test_import_writes_self_reported_series(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for n in range(3):
                path = Path(tmp) / f"rep{n}.json"
                path.write_text(json.dumps(fixture()), encoding="utf-8")
                files.append(str(path))
            out = Path(tmp) / "results"
            code = main(["import", *files, "--out", str(out)])
            self.assertEqual(code, 0)
            series = list(out.iterdir())
            self.assertEqual(len(series), 1)
            self.assertTrue(series[0].name.endswith("_SELF_REPORTED"))
            summary = (series[0] / "summary.md").read_text(encoding="utf-8")
            self.assertIn("SELF_REPORTED", summary)
            self.assertTrue((series[0] / "rep_03" / "latencies.csv").exists())
            self.assertTrue((series[0] / "series.json").exists())

    def test_import_rejects_wrong_scenario(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rep.json"
            data = fixture()
            data["scenario"]["sha256"] = "1" * 64
            path.write_text(json.dumps(data), encoding="utf-8")
            code = main(["import", str(path), "--out", str(Path(tmp) / "r")])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()


class EmbeddedScenarioTests(unittest.TestCase):
    def test_app_asset_is_the_same_scenario_as_the_bench(self):
        asset = Path(__file__).resolve().parents[2] / "engine" / "sample" / "src" / "main" / "assets" / "bench" / "standard_session_v1.json"
        self.assertEqual(asset.read_bytes(), SCENARIO.read_bytes())
