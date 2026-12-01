package com.casoaberto.engine.orchestrator

import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.StandardOpenOption

/** Where a measurement was taken. Results from the emulator are never performance claims. */
enum class MeasurementEnvironment { EMULATOR, DEVICE }

/**
 * Per-turn timings in milliseconds, relative to the end of speech (VAD) unless noted.
 * -1 means the stage was not reached in this turn.
 */
data class TurnMetrics(
    val turn: Int,
    val level: DeviceLevel,
    val sttFinalMs: Long,
    val mindMs: Long,
    val firstSentenceMs: Long,
    val ttsFirstSampleMs: Long,
    val firstAudioMs: Long,
    val anticipated: Boolean,
    val anticipationSavedMs: Long,
    val rejectedSentences: Int,
    val interrupted: Boolean,
    val completed: Boolean,
)

fun interface TelemetrySink {
    fun record(metrics: TurnMetrics)
}

/**
 * Appends one CSV row per turn. The file name must carry the environment label
 * (e.g. `EMULATOR_turns.csv`), so emulator numbers cannot be mistaken for device numbers.
 */
class CsvTelemetrySink(
    private val file: Path,
    private val environment: MeasurementEnvironment,
) : TelemetrySink {
    init {
        require(file.fileName.toString().startsWith(environment.name)) {
            "file name must start with ${environment.name}, got ${file.fileName}"
        }
        if (!Files.exists(file)) Files.writeString(file, HEADER + "\n")
    }

    override fun record(metrics: TurnMetrics) {
        val m = metrics
        val row = listOf(
            environment.name, m.turn, m.level, m.sttFinalMs, m.mindMs, m.firstSentenceMs,
            m.ttsFirstSampleMs, m.firstAudioMs, m.anticipated, m.anticipationSavedMs,
            m.rejectedSentences, m.interrupted, m.completed,
        ).joinToString(",")
        Files.writeString(file, row + "\n", StandardOpenOption.APPEND, StandardOpenOption.CREATE)
    }

    companion object {
        const val HEADER =
            "environment,turn,level,stt_final_ms,mind_ms,first_sentence_ms,tts_first_sample_ms," +
                "first_audio_ms,anticipated,anticipation_saved_ms,rejected_sentences,interrupted,completed"
    }
}
