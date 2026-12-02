@file:OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)

package com.casoaberto.engine.orchestrator

import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.test.TestCoroutineScheduler
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest
import java.io.File
import java.nio.file.Files
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertTrue

/**
 * All timings here are virtual (runTest). They prove ordering and cancellation, not device speed.
 */
class OrchestratorTest {
    private val standardProfile = DeviceSample(ramMb = 8_192, tempC = 30f, batteryPct = 80, charging = true)

    private fun testClock(testScheduler: TestCoroutineScheduler) = Clock { testScheduler.currentTime }

    @Test
    fun firstSentenceIsPlayedBeforeTheResponseIsFinished() =
        runTest {
            val clock = testClock(testScheduler)
            val player = FakePlayer(clock, playMs = 50)
            val telemetry = RecordingTelemetry()
            val orchestrator =
                Orchestrator(
                    scope = this, clock = clock,
                    ear = Ear { flowOf(EarEvent.Final("onde você estava?", speechEndMs = 0)) },
                    mind = FakeMind(),
                    mouth =
                        FakeMouth {
                            emit("Primeira frase. ")
                            delay(1_000)
                            emit("Segunda frase.")
                        },
                    checker = Checker { true },
                    voice = Voice { _, _, _ -> flowOf(AudioChunk(floatArrayOf(0.1f), 16_000)) },
                    player = player,
                    ui = UiSink { },
                    telemetry = telemetry,
                    profile = DeviceProfileController(ProfileConfig(), standardProfile),
                )
            orchestrator.run()
            advanceUntilIdle()

            assertEquals(2, player.playedAt.size)
            assertTrue(player.playedAt.first() < 1_000, "first sentence should start before the mouth finishes")
            val row = telemetry.rows.single()
            assertTrue(row.completed)
            assertTrue(row.firstAudioMs in 0 until 1_000)
        }

    @Test
    fun playerSpeechStopsTheVoiceAndIsRecordedAsAnInterruption() =
        runTest {
            val clock = testClock(testScheduler)
            val player = FakePlayer(clock, playMs = 200)
            val mind = FakeMind()
            val telemetry = RecordingTelemetry()
            val orchestrator =
                Orchestrator(
                    scope = this, clock = clock,
                    ear =
                        Ear {
                            flow {
                                emit(EarEvent.Final("pergunta", speechEndMs = 0))
                                delay(800)
                                emit(EarEvent.SpeechStart(atMs = clock.nowMs()))
                            }
                        },
                    mind = mind,
                    mouth =
                        FakeMouth {
                            emit("Uma frase longa. ")
                            delay(10_000)
                            emit("Outra frase.")
                        },
                    checker = Checker { true },
                    voice = Voice { _, _, _ -> flowOf(AudioChunk(floatArrayOf(0.1f), 16_000)) },
                    player = player,
                    ui = UiSink { },
                    telemetry = telemetry,
                    profile = DeviceProfileController(ProfileConfig(), standardProfile),
                )
            orchestrator.run()
            advanceUntilIdle()

            assertEquals(1, player.stops)
            assertEquals(listOf(0), mind.interruptions)
            val row = telemetry.rows.single()
            assertTrue(row.interrupted)
            assertFalse(row.completed)
        }

    @Test
    fun speechInsideTheGraceWindowIsIgnored() =
        runTest {
            val clock = testClock(testScheduler)
            val player = FakePlayer(clock, playMs = 500)
            val mind = FakeMind()
            val orchestrator =
                Orchestrator(
                    scope = this, clock = clock,
                    ear =
                        Ear {
                            flow {
                                emit(EarEvent.Final("pergunta", speechEndMs = 0))
                                delay(100) // inside the 300 ms grace after the first audio
                                emit(EarEvent.SpeechStart(atMs = clock.nowMs()))
                            }
                        },
                    mind = mind,
                    mouth = FakeMouth { emit("Uma frase. ") },
                    checker = Checker { true },
                    voice = Voice { _, _, _ -> flowOf(AudioChunk(floatArrayOf(0.1f), 16_000)) },
                    player = player,
                    ui = UiSink { },
                    telemetry = RecordingTelemetry(),
                    profile = DeviceProfileController(ProfileConfig(), standardProfile),
                )
            orchestrator.run()
            advanceUntilIdle()

            assertEquals(0, player.stops)
            assertTrue(mind.interruptions.isEmpty())
        }

    @Test
    fun anticipatedResponseIsReusedWhenTheIntentMatches() =
        runTest {
            val clock = testClock(testScheduler)
            val mind =
                FakeMind(
                    intentOf = { t -> if (t.startsWith("onde")) "ask_location" else null },
                    decideDelayMs = 300,
                )
            val telemetry = RecordingTelemetry()
            val orchestrator =
                Orchestrator(
                    scope = this, clock = clock,
                    ear =
                        Ear {
                            flow {
                                emit(EarEvent.Partial("onde"))
                                delay(100)
                                emit(EarEvent.Partial("onde estava"))
                                delay(100)
                                emit(EarEvent.Partial("onde estava você"))
                                delay(400)
                                emit(EarEvent.Final("onde estava você?", speechEndMs = 500))
                            }
                        },
                    mind = mind,
                    mouth = FakeMouth { emit("Estava em casa.") },
                    checker = Checker { true },
                    voice = Voice { _, _, _ -> flowOf(AudioChunk(floatArrayOf(0.1f), 16_000)) },
                    player = FakePlayer(clock, playMs = 10),
                    ui = UiSink { },
                    telemetry = telemetry,
                    profile = DeviceProfileController(ProfileConfig(), standardProfile),
                )
            orchestrator.run()
            advanceUntilIdle()

            val stats = orchestrator.anticipationStats
            assertEquals(1, stats.started)
            assertEquals(1, stats.hits)
            assertEquals(0, stats.misses)
            assertEquals(300L, stats.savedMs)
            assertTrue(telemetry.rows.single().anticipated)
            assertEquals(listOf("onde estava você?"), mind.commits)
            assertTrue(mind.decides.contains("onde estava você" to true), "speculation must not be a commit")
        }

    @Test
    fun anticipationIsDiscardedWhenTheFinalIntentDiffers() =
        runTest {
            val clock = testClock(testScheduler)
            val mind =
                FakeMind(intentOf = { t ->
                    when {
                        t.startsWith("onde") -> "ask_location"
                        t.startsWith("quem") -> "ask_suspect"
                        else -> null
                    }
                }, decideDelayMs = 300)
            val telemetry = RecordingTelemetry()
            val orchestrator =
                Orchestrator(
                    scope = this, clock = clock,
                    ear =
                        Ear {
                            flow {
                                emit(EarEvent.Partial("onde"))
                                delay(100)
                                emit(EarEvent.Partial("onde estava"))
                                delay(100)
                                emit(EarEvent.Partial("onde estava você"))
                                delay(100)
                                emit(EarEvent.Final("quem matou?", speechEndMs = 300))
                            }
                        },
                    mind = mind,
                    mouth = FakeMouth { emit("Não sei.") },
                    checker = Checker { true },
                    voice = Voice { _, _, _ -> flowOf(AudioChunk(floatArrayOf(0.1f), 16_000)) },
                    player = FakePlayer(clock, playMs = 10),
                    ui = UiSink { },
                    telemetry = telemetry,
                    profile = DeviceProfileController(ProfileConfig(), standardProfile),
                )
            orchestrator.run()
            advanceUntilIdle()

            assertEquals(0, orchestrator.anticipationStats.hits)
            assertEquals(1, orchestrator.anticipationStats.misses)
            assertFalse(telemetry.rows.single().anticipated)
            assertEquals(listOf("quem matou?"), mind.commits)
        }

    @Test
    fun rejectedSentenceIsReplacedByTheFallbackAndCounted() =
        runTest {
            val clock = testClock(testScheduler)
            val shown = mutableListOf<String>()
            val telemetry = RecordingTelemetry()
            val orchestrator =
                Orchestrator(
                    scope = this, clock = clock,
                    ear = Ear { flowOf(EarEvent.Final("pergunta", speechEndMs = 0)) },
                    mind = FakeMind(),
                    mouth = FakeMouth { emit("Frase proibida. ") },
                    checker = Checker { !it.contains("proibida") },
                    voice = Voice { _, _, _ -> flowOf(AudioChunk(floatArrayOf(0.1f), 16_000)) },
                    player = FakePlayer(clock, playMs = 10),
                    ui = UiSink { shown += it },
                    telemetry = telemetry,
                    profile = DeviceProfileController(ProfileConfig(), standardProfile),
                )
            orchestrator.run()
            advanceUntilIdle()

            assertEquals(listOf(OrchestratorConfig().fallbackSentence), shown)
            assertEquals(1, telemetry.rows.single().rejectedSentences)
        }

    @Test
    fun csvSinkRefusesFilesThatDoNotCarryTheEnvironmentLabel() {
        val dir = Files.createTempDirectory("telemetry").toFile()
        assertFailsWith<IllegalArgumentException> {
            CsvTelemetrySink(File(dir, "turns.csv"), MeasurementEnvironment.EMULATOR)
        }
        val sink = CsvTelemetrySink(File(dir, "EMULATOR_turns.csv"), MeasurementEnvironment.EMULATOR)
        sink.record(
            TurnMetrics(1, DeviceLevel.STANDARD, 5, 0, 10, 20, 30, false, 0, 0, false, true),
        )
        val lines = File(dir, "EMULATOR_turns.csv").readLines()
        assertEquals(2, lines.size)
        assertTrue(lines[1].startsWith("EMULATOR,1,STANDARD,"))
    }
}
