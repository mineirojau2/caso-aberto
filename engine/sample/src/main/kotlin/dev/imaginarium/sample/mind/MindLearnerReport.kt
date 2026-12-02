package dev.imaginarium.sample.mind

import android.app.ActivityManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Build
import android.os.Debug
import dev.imaginarium.mind.learner.DeviceConditions
import dev.imaginarium.mind.learner.LearnResult
import dev.imaginarium.mind.learner.LearnerConfig
import dev.imaginarium.mind.learner.MindLearner
import dev.imaginarium.mind.learner.SkipReason
import dev.imaginarium.sample.BuildConfig
import java.io.File
import java.util.Locale
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

/** Battery and charging state read from the system; idle is declared by the person in the screen. */
class BatteryConditions(
    private val context: Context,
    private val idleDeclared: Boolean,
) : DeviceConditions {
    override fun isCharging(): Boolean = readBattery().charging

    override fun isIdle(): Boolean = idleDeclared

    override fun batteryPercent(): Int = readBattery().pct

    fun readBattery(): BatteryReading {
        val intent = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = intent?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = intent?.getIntExtra(BatteryManager.EXTRA_SCALE, PERCENT) ?: PERCENT
        val status = intent?.getIntExtra(BatteryManager.EXTRA_STATUS, -1) ?: -1
        val tenths = intent?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0
        return BatteryReading(
            pct = if (level < 0 || scale <= 0) -1 else level * PERCENT / scale,
            tempC = tenths / TENTHS,
            charging =
                status == BatteryManager.BATTERY_STATUS_CHARGING ||
                    status == BatteryManager.BATTERY_STATUS_FULL,
        )
    }

    private companion object {
        const val PERCENT = 100
        const val TENTHS = 10.0
    }
}

data class BatteryReading(val pct: Int, val tempC: Double, val charging: Boolean)

/**
 * Collects the protocol numbers of one learning session (CLAUDE.md section 9): updates made,
 * time spent in them, peak PSS, battery at start and end. Writes a raw CSV and a Markdown summary.
 * Every file is marked SYNTHETIC because the games are simulated on the phone.
 */
class MindLearnerReport(
    private val context: Context,
    private val policyAsset: String,
    private val config: LearnerConfig,
    private val idleDeclared: Boolean,
    private val seed: Int,
) {
    private val startedAt: Instant = Instant.now()
    private val rows = StringBuilder(CSV_HEADER)
    private val updateMs = mutableListOf<Double>()
    private val skips = mutableMapOf<SkipReason, Int>()
    private var updates = 0
    private var first: Sample? = null
    private var last: Sample? = null
    private var peakPssKb = 0
    private val battery = BatteryConditions(context, idleDeclared)

    private data class Sample(val pssKb: Int, val batteryPct: Int, val tempC: Double, val charging: Boolean)

    /** Reads PSS and battery and logs one sample row. */
    fun sample(tS: Double) {
        val mem = Debug.MemoryInfo()
        Debug.getMemoryInfo(mem)
        val b = battery.readBattery()
        val s = Sample(mem.totalPss, b.pct, b.tempC, b.charging)
        if (first == null) first = s
        last = s
        if (s.pssKb > peakPssKb) peakPssKb = s.pssKb
        rows.append(f("%.1f,sample,,,,,%d,%d,%.1f,%s\n", tS, s.pssKb, s.batteryPct, s.tempC, s.charging))
    }

    /** Logs the outcome of one game's update attempt. */
    fun game(tS: Double, result: LearnResult, ms: Double) {
        when (result) {
            is LearnResult.Updated -> {
                updates += 1
                updateMs += ms
                rows.append(f("%.1f,updated,,%.4f,%.4f,%.4f,,,,\n", tS, result.reward, result.advantage, ms))
            }
            is LearnResult.Skipped -> {
                skips[result.reason] = (skips[result.reason] ?: 0) + 1
                rows.append(f("%.1f,skipped,%s,,,,,,,\n", tS, result.reason.name))
            }
        }
    }

    fun summaryLine(): String {
        val skipped = skips.values.sum()
        return "Atualizações: $updates. Puladas: $skipped. Pico PSS: ${peakPssKb / KB_PER_MB} MB."
    }

    /** Writes the raw CSV, the Markdown summary and the learned weights. Returns the two report files. */
    fun finish(learnedJson: String): Pair<File, File> {
        val dir = File(context.filesDir, "mind").apply { mkdirs() }
        val stamp = DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss").withZone(ZoneOffset.UTC).format(startedAt)
        val raw = File(dir, "SYNTHETIC_mind_learner_${stamp}_raw.csv")
        val summary = File(dir, "SYNTHETIC_mind_learner_${stamp}_summary.md")
        raw.writeText(rows.toString())
        summary.writeText(markdown())
        File(dir, "learned_policy.json").writeText(learnedJson)
        return Pair(raw, summary)
    }

    private fun markdown(): String {
        val sorted = updateMs.sorted()
        val f0 = first
        val l0 = last
        val lines = mutableListOf(
            "# Sessão de aprendizado no celular (SYNTHETIC)",
            "",
            "- Data (UTC): $startedAt",
            "- Commit do app: ${BuildConfig.GIT_COMMIT}",
            "- Aparelho: ${Build.MANUFACTURER} ${Build.MODEL}",
            "- Chip: ${chipName()}",
            "- Android: ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})",
            "- RAM: ${f("%.1f", ramGb())} GB",
            "- Modelo inicial: $policyAsset (SYNTHETIC)",
            "- Semente dos jogos simulados: $seed",
            "- Ocioso declarado pela pessoa: $idleDeclared",
            "- Limite de atualizações por sessão: ${config.maxUpdatesPerSession}",
            "- Limite de tempo de atualização por sessão (ms): ${config.maxUpdateMillisPerSession}",
            "",
            "## Atualizações",
            "",
            "- Atualizações feitas: $updates",
            "- Tempo total nas atualizações: ${f("%.1f", updateMs.sum())} ms",
            "- Mediana por atualização: ${f("%.3f", percentile(sorted, MEDIAN))} ms",
            "- p90 por atualização: ${f("%.3f", percentile(sorted, P90))} ms",
            "- Puladas, por motivo:",
        )
        if (skips.isEmpty()) {
            lines += "  - nenhuma"
        } else {
            for ((reason, count) in skips) lines += "  - ${reason.name}: $count"
        }
        lines += listOf(
            "",
            "## Memória e bateria",
            "",
            "- PSS no início: ${f0?.pssKb ?: -1} KB; pico: $peakPssKb KB; no fim: ${l0?.pssKb ?: -1} KB",
            "- Bateria no início: ${f0?.batteryPct ?: -1}%; no fim: ${l0?.batteryPct ?: -1}%",
            "- Temperatura no início: ${f("%.1f", f0?.tempC ?: -1.0)} °C; no fim: ${f("%.1f", l0?.tempC ?: -1.0)} °C",
            "",
            "Medição de desempenho só vale em aparelho físico. Jogos e respostas são simulados no aparelho;",
            "os números de custo (atualização, memória, bateria) valem para o tamanho da rede, não para uma partida real.",
        )
        return lines.joinToString("\n") + "\n"
    }

    private fun f(pattern: String, vararg args: Any): String = String.format(Locale.ROOT, pattern, *args)

    private fun percentile(sorted: List<Double>, q: Double): Double {
        if (sorted.isEmpty()) return -1.0
        val idx = ((sorted.size - 1) * q).toInt()
        return sorted[idx]
    }

    private fun chipName(): String =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) Build.SOC_MODEL else Build.HARDWARE

    private fun ramGb(): Double {
        val info = ActivityManager.MemoryInfo()
        (context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
        return Math.round(info.totalMem / BYTES_PER_GB * TENTHS) / TENTHS
    }

    private companion object {
        const val CSV_HEADER = "t_s,event,skip_reason,reward,advantage,update_ms,pss_kb,battery_pct,temp_c,charging\n"
        const val KB_PER_MB = 1024
        const val MEDIAN = 0.5
        const val P90 = 0.9
        const val TENTHS = 10.0
        const val BYTES_PER_GB = 1024.0 * 1024.0 * 1024.0
    }
}
