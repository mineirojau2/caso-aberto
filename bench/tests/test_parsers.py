"""Unit tests for the bench parsers and statistics.

The fixtures are hand-written samples of the output format, not device
measurements. They only test that the parsers read the format they expect.
"""

import unittest

from caso_bench.parsers import (
    ParseError,
    parse_adb_devices,
    parse_battery,
    parse_marker,
    parse_mem_total_kb,
    parse_meminfo_total_pss_kb,
    parse_pid,
)
from caso_bench.session import check_start_conditions, pair_latencies
from caso_bench.parsers import BatteryState, Marker
from caso_bench.stats import median, percentile, stdev

ADB_DEVICES = """List of devices attached
R5CT123ABC             device usb:1-1 product:x model:Redmi_Note_12 device:x transport_id:1
emulator-5554          device product:sdk model:sdk_gphone device:x transport_id:2
9A1B2C3D               unauthorized usb:1-2 transport_id:3

"""

BATTERY = """Current Battery Service state:
  AC powered: false
  USB powered: false
  Wireless powered: false
  Dock powered: false
  status: 3
  health: 2
  present: true
  level: 87
  scale: 100
  voltage: 4012
  temperature: 312
  technology: Li-ion
"""

MEMINFO = """Applications Memory Usage (in Kilobytes):
Uptime: 1000 Realtime: 1000

** MEMINFO in pid 4242 [br.example.app] **
                   Pss  Private  Private  SwapPss
                 Total    Dirty    Clean    Dirty
Native Heap     120000   119000      100        0
TOTAL           345678   300000     2000     1200

 App Summary
                       Pss(KB)
TOTAL PSS:          345678            TOTAL RSS:       400000
"""


class ParserTests(unittest.TestCase):
    def test_adb_devices_flags_physical_and_emulator(self):
        devices = parse_adb_devices(ADB_DEVICES)
        self.assertEqual(len(devices), 3)
        self.assertTrue(devices[0].is_physical_ready)
        self.assertEqual(devices[0].model, "Redmi_Note_12")
        self.assertTrue(devices[1].is_emulator)
        self.assertFalse(devices[1].is_physical_ready)
        self.assertEqual(devices[2].state, "unauthorized")

    def test_battery(self):
        state = parse_battery(BATTERY)
        self.assertEqual(state.level_pct, 87)
        self.assertAlmostEqual(state.temp_c, 31.2)
        self.assertFalse(state.powered)

    def test_battery_charging(self):
        self.assertTrue(parse_battery(BATTERY.replace("USB powered: false", "USB powered: true")).powered)

    def test_battery_missing_fields_raise(self):
        with self.assertRaises(ParseError):
            parse_battery("nothing here")

    def test_meminfo_total_pss(self):
        self.assertEqual(parse_meminfo_total_pss_kb(MEMINFO), 345678)

    def test_meminfo_missing_raises(self):
        with self.assertRaises(ParseError):
            parse_meminfo_total_pss_kb("no totals")

    def test_mem_total(self):
        self.assertEqual(parse_mem_total_kb("MemTotal:       8000000 kB\nMemFree: 1 kB\n"), 8000000)

    def test_pid(self):
        self.assertEqual(parse_pid("4242 4000\n"), 4242)
        self.assertIsNone(parse_pid(""))

    def test_marker(self):
        m = parse_marker("1767139200.123 I/CasoBench( 4242): BENCH end_of_speech turn=3")
        self.assertIsNotNone(m)
        self.assertEqual((m.event, m.turn), ("end_of_speech", 3))
        self.assertIsNone(parse_marker("1767139200.123 I/OtherTag( 1): BENCH first_audio turn=3"))
        session_done = parse_marker("1767139300.000 I/CasoBench( 4242): BENCH session_done")
        self.assertIsNone(session_done.turn)

    def test_latency_pairing(self):
        markers = [
            Marker(10.0, "end_of_speech", 1, ""),
            Marker(10.8, "first_audio", 1, ""),
            Marker(20.0, "end_of_speech", 2, ""),
            Marker(21.5, "first_audio", 2, ""),
            Marker(30.0, "end_of_speech", 3, ""),  # no answer for turn 3
        ]
        out = pair_latencies(markers)
        self.assertEqual([t.turn for t in out], [1, 2])
        self.assertAlmostEqual(out[0].latency_ms, 800.0)
        self.assertAlmostEqual(out[1].latency_ms, 1500.0)

    def test_start_conditions(self):
        ok = check_start_conditions(BatteryState(85, 30.0, False), allow_charging=False)
        self.assertEqual(ok, [])
        self.assertEqual(len(check_start_conditions(BatteryState(95, 30.0, False), allow_charging=False)), 1)
        self.assertEqual(len(check_start_conditions(BatteryState(85, 30.0, True), allow_charging=False)), 1)
        self.assertEqual(check_start_conditions(BatteryState(85, 30.0, True), allow_charging=True), [])


class StatsTests(unittest.TestCase):
    def test_median_and_percentile(self):
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertAlmostEqual(percentile([1, 2, 3, 4, 5], 90), 4.6)
        self.assertEqual(percentile([7], 90), 7)

    def test_stdev(self):
        self.assertEqual(stdev([5]), 0.0)
        self.assertAlmostEqual(stdev([2, 4, 4, 4, 5, 5, 7, 9]), 2.138089935)


if __name__ == "__main__":
    unittest.main()
