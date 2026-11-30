package dev.imaginarium.sample.bench

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Tests on fixed inputs. They check the logic, not device numbers. */
class BenchLogicTest {
    @Test
    fun startProblemsFollowTheProtocol() {
        assertTrue(BenchProtocol.startProblems(85, charging = false).isEmpty())
        assertEquals(1, BenchProtocol.startProblems(95, charging = false).size)
        assertEquals(1, BenchProtocol.startProblems(85, charging = true).size)
        assertEquals(2, BenchProtocol.startProblems(79, charging = true).size)
    }

    @Test
    fun latencyPairsEachTurnOnce() {
        val markers =
            listOf(
                BenchMarker(10.0, "end_of_speech", 1),
                BenchMarker(10.8, "first_audio", 1),
                BenchMarker(20.0, "end_of_speech", 2),
                BenchMarker(21.5, "first_audio", 2),
                BenchMarker(30.0, "end_of_speech", 3),
                BenchMarker(31.0, "session_start", null),
            )
        val out = pairLatencies(markers)
        assertEquals(listOf(1, 2), out.map { it.turn })
        assertEquals(800.0, out[0].latencyMs, 1e-6)
        assertEquals(1500.0, out[1].latencyMs, 1e-6)
    }

    @Test
    fun jsonStringEscapesOnlyWhatJsonNeeds() {
        assertEquals("\"a\\\"b\\\\c\\n\"", jsonString("a\"b\\c\n"))
        assertEquals("\"\\u0001\"", jsonString("\u0001"))
        assertEquals("\"olá\"", jsonString("olá"))
    }

    @Test
    fun numbersUseADotWhateverTheLocale() {
        assertEquals("1.5", jsonNumber(1.5, 1))
        assertEquals("0.250", jsonNumber(0.25, 3))
    }

    @Test
    fun sha256MatchesKnownDigest() {
        assertEquals(
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            sha256Hex("abc".toByteArray()),
        )
    }

    @Test
    fun exportJsonHasTheKeysThePythonReaderRequires() {
        val meta =
            BenchExportMeta(
                packageName = "dev.imaginarium.sample",
                versionName = "0.1.0",
                versionCode = 1,
                buildType = "debug",
                gitCommit = "abc",
                deviceModel = "FIXTURE",
                android = "14",
                sdk = 34,
                chip = "fixture",
                ramGb = 8.0,
                scenarioId = "standard_session_v1",
                scenarioSha256 = "x",
                scenarioDurationS = 1800,
                startedUtc = "2026-12-01T10:00:00Z",
                durationS = 60.0,
                completed = true,
                batteryStartPct = 86,
                chargingAtStart = false,
                deviations = emptyList(),
            )
        val json =
            buildExportJson(
                meta,
                listOf(BenchSample(0.0, 300000, 86, 30.1, false)),
                listOf(
                    BenchMarker(5.0, "end_of_speech", 1),
                    BenchMarker(6.0, "session_done", null),
                ),
            )
        val keys =
            listOf(
                "\"format\": \"caso-bench-session\"",
                "\"format_version\": 1",
                "\"samples\"",
                "\"markers\"",
                "\"completed\": true",
                "\"turn\": null",
                "\"deviations\": []",
            )
        for (key in keys) {
            assertTrue("missing $key", json.contains(key))
        }
    }
}
