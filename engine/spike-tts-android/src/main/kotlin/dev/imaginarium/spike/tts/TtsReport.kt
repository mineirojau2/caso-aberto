package dev.imaginarium.spike.tts

import kotlin.math.abs
import kotlin.math.sqrt

/** Text reports for the TTS spike screen. Numbers are formatted here, not measured here. */
object TtsReport {
    private const val SILENCE_RMS = 0.005
    private const val KB_PER_MB = 1024

    fun single(
        phrase: String,
        synthesis: Synthesis,
        batteryBefore: Int,
        batteryAfter: Int,
    ): String {
        val samples = synthesis.samples
        val seconds = if (synthesis.rate > 0) samples.size.toDouble() / synthesis.rate else 0.0
        val peak = samples.maxOfOrNull { abs(it) } ?: 0f
        val rms = if (samples.isEmpty()) 0.0 else sqrt(samples.sumOf { (it * it).toDouble() } / samples.size)
        val audible = samples.isNotEmpty() && rms > SILENCE_RMS
        val timing = synthesis.timing
        return "Frase: \"$phrase\"\n\n" +
            (if (audible) "OK: áudio com fala\n" else "FALHA: áudio vazio ou silencioso\n") +
            "[amostras: ${samples.size}, ${synthesis.rate} Hz, ${"%.2f".format(seconds)} s]\n" +
            "[pico ${"%.3f".format(peak)}, RMS ${"%.4f".format(rms)}]\n" +
            "[carga da voz: ${synthesis.loadMs} ms (0 = já carregada)]\n" +
            "[síntese total: ${"%.0f".format(timing.totalMs)} ms, trechos: ${timing.chunks}, " +
            "primeiro trecho: ${"%.0f".format(timing.firstChunkMs)} ms]\n" +
            "[PSS de pico: ${timing.peakPssKb / KB_PER_MB} MB]\n" +
            "[bateria: $batteryBefore% -> $batteryAfter%]\n" +
            "[aparelho: ${DeviceInfo.line()}]"
    }

    fun repeats(
        phrase: String,
        runs: List<Synthesis>,
        batteryBefore: Int,
        batteryAfter: Int,
    ): String {
        val lines =
            runs.mapIndexed { index, run ->
                val timing = run.timing
                "run ${index + 1}: primeiro trecho ${"%.0f".format(timing.firstChunkMs)} ms, " +
                    "total ${"%.0f".format(timing.totalMs)} ms, trechos ${timing.chunks}, " +
                    "PSS de pico ${timing.peakPssKb / KB_PER_MB} MB"
            }
        val firsts = runs.map { it.timing.firstChunkMs }
        val totals = runs.map { it.timing.totalMs }
        return "Frase (dois trechos): \"$phrase\"\n\n" +
            lines.joinToString("\n") + "\n\n" +
            "mediana primeiro trecho: ${"%.0f".format(median(firsts))} ms\n" +
            "mediana total: ${"%.0f".format(median(totals))} ms\n" +
            "PSS de pico (maior): ${runs.maxOf { it.timing.peakPssKb } / KB_PER_MB} MB\n" +
            "carga da voz na 1ª rodada: ${runs.first().loadMs} ms\n" +
            "[bateria: $batteryBefore% -> $batteryAfter%]\n" +
            "[aparelho: ${DeviceInfo.line()}]"
    }

    private fun median(values: List<Double>): Double {
        val sorted = values.sorted()
        val middle = sorted.size / 2
        return if (sorted.size % 2 == 1) sorted[middle] else (sorted[middle - 1] + sorted[middle]) / 2
    }
}
