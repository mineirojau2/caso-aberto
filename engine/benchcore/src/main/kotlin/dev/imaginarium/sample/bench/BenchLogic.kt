package dev.imaginarium.sample.bench

import java.security.MessageDigest
import java.util.Locale
import kotlin.math.ceil
import kotlin.math.floor

private const val MIN_START_BATTERY_PCT = 80
private const val MAX_START_BATTERY_PCT = 90
private const val NANOS_PER_SECOND = 1_000_000_000.0
private const val MS_PER_SECOND = 1000.0

/** One reading of the phone state during a bench session. Times are seconds since session start. */
data class BenchSample(
    val tS: Double,
    val pssKb: Int,
    val batteryPct: Int,
    val tempC: Double,
    val charging: Boolean,
)

/** An event the engine reports: end of speech or first audio, with the turn number. */
data class BenchMarker(
    val tS: Double,
    val event: String,
    val turn: Int?,
)

/** Perceived latency of one turn, in milliseconds. */
data class BenchLatency(
    val turn: Int,
    val latencyMs: Double,
)

/** Start conditions of CLAUDE.md section 9: battery 80 to 90 percent and not charging. */
object BenchProtocol {
    fun startProblems(
        batteryPct: Int,
        charging: Boolean,
    ): List<String> {
        val problems = mutableListOf<String>()
        if (batteryPct !in MIN_START_BATTERY_PCT..MAX_START_BATTERY_PCT) {
            problems += "battery is $batteryPct%, the protocol needs 80 to 90%"
        }
        if (charging) {
            problems += "the phone is charging; unplug it for battery measurements"
        }
        return problems
    }
}

/** Collects samples and markers. The clock is injected so the logic runs on the JVM in tests. */
class BenchRecorder(
    private val nowNanos: () -> Long,
    private val startNanos: Long,
) {
    val samples = mutableListOf<BenchSample>()
    val markers = mutableListOf<BenchMarker>()

    fun elapsedS(): Double = (nowNanos() - startNanos) / NANOS_PER_SECOND

    /** Called from the engine's threads, so access is synchronized. */
    @Synchronized
    fun mark(
        event: String,
        turn: Int? = null,
    ) {
        markers += BenchMarker(elapsedS(), event, turn)
    }

    @Synchronized
    fun snapshotMarkers(): List<BenchMarker> = markers.toList()

    fun snapshotSamples(): List<BenchSample> = samples.toList()
}

/** Latency per turn: the first `first_audio` minus the `end_of_speech` of the same turn. */
fun pairLatencies(markers: List<BenchMarker>): List<BenchLatency> {
    val pending = HashMap<Int, Double>()
    val out = mutableListOf<BenchLatency>()
    for (marker in markers.sortedBy { it.tS }) {
        val turn = marker.turn ?: continue
        when (marker.event) {
            "end_of_speech" -> pending[turn] = marker.tS
            "first_audio" ->
                pending.remove(turn)?.let { started ->
                    out += BenchLatency(turn, (marker.tS - started) * MS_PER_SECOND)
                }
        }
    }
    return out
}

fun sha256Hex(bytes: ByteArray): String {
    val digest = MessageDigest.getInstance("SHA-256").digest(bytes)
    return digest.joinToString("") { "%02x".format(it) }
}

/** Fixed-point number for JSON, always with a dot, whatever the phone's locale. */
fun jsonNumber(
    value: Double,
    decimals: Int,
): String = String.format(Locale.ROOT, "%.${decimals}f", value)

/** Quotes a string for JSON. Only what JSON requires is escaped. */
fun jsonString(text: String): String =
    buildString {
        append('"')
        for (c in text) {
            when {
                c == '"' -> append("\\\"")
                c == '\\' -> append("\\\\")
                c == '\n' -> append("\\n")
                c == '\r' -> append("\\r")
                c == '\t' -> append("\\t")
                c < ' ' -> append(String.format(Locale.ROOT, "\\u%04x", c.code))
                else -> append(c)
            }
        }
        append('"')
    }

/** Linear-interpolation percentile, pct in [0, 100]. The list must not be empty. */
fun percentile(
    values: List<Double>,
    pct: Double,
): Double {
    require(values.isNotEmpty()) { "percentile of an empty list" }
    require(pct in 0.0..PERCENT_MAX) { "pct must be between 0 and 100" }
    val sorted = values.sorted()
    val rank = (sorted.size - 1) * pct / PERCENT_MAX
    val low = floor(rank).toInt()
    val high = ceil(rank).toInt()
    return sorted[low] + (sorted[high] - sorted[low]) * (rank - low)
}

fun median(values: List<Double>): Double = percentile(values, MEDIAN_PERCENT)

private const val PERCENT_MAX = 100.0
private const val MEDIAN_PERCENT = 50.0
