package dev.imaginarium.spike.llm

/** Text reports for the LLM spike screen. Numbers are formatted here, not measured here. */
object LlmReport {
    private const val KB_PER_MB = 1024

    fun single(
        answer: LlmSpikeActivity.Answer,
        batteryBefore: Int,
        batteryAfter: Int,
    ): String =
        "${answer.text}\n\n" +
            "[carga do modelo: ${answer.loadMs} ms (0 = já carregado)]\n" +
            "[geração: ${answer.generateMs} ms]\n" +
            "[PSS de pico na geração: ${answer.peakPssKb / KB_PER_MB} MB]\n" +
            "[bateria: $batteryBefore% -> $batteryAfter%]\n" +
            "[aparelho: ${DeviceInfo.line()}]"

    fun repeats(
        runs: List<LlmSpikeActivity.Answer>,
        batteryBefore: Int,
        batteryAfter: Int,
    ): String {
        val lines =
            runs.mapIndexed { index, run ->
                "run ${index + 1}: geração ${run.generateMs} ms, PSS de pico ${run.peakPssKb / KB_PER_MB} MB"
            }
        return lines.joinToString("\n") + "\n\n" +
            "mediana geração: ${median(runs.map { it.generateMs.toDouble() }).toLong()} ms\n" +
            "PSS de pico (maior): ${runs.maxOf { it.peakPssKb } / KB_PER_MB} MB\n" +
            "carga do modelo na 1ª rodada: ${runs.first().loadMs} ms\n" +
            "[bateria: $batteryBefore% -> $batteryAfter%]\n" +
            "[aparelho: ${DeviceInfo.line()}]"
    }

    private fun median(values: List<Double>): Double {
        val sorted = values.sorted()
        val middle = sorted.size / 2
        return if (sorted.size % 2 == 1) sorted[middle] else (sorted[middle - 1] + sorted[middle]) / 2
    }
}
