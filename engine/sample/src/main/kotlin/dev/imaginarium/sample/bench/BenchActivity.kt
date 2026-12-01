package dev.imaginarium.sample.bench

import android.app.Activity
import android.app.ActivityManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.os.Debug
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.widget.Button
import android.widget.CheckBox
import android.widget.TextView
import androidx.core.content.FileProvider
import dev.imaginarium.sample.BuildConfig
import dev.imaginarium.sample.R
import org.json.JSONObject
import java.io.File
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

/**
 * Bench mode: runs a standard session on this phone and writes a `caso-bench-session` file.
 * The phone measures itself (PSS, battery, temperature) and the engine reports the markers
 * through [BenchHooks]. No USB debugging is needed. See docs/device_lab.md.
 */
class BenchActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var ignoreProtocol: CheckBox
    private lateinit var startButton: Button
    private lateinit var exportButton: Button

    private val handler = Handler(Looper.getMainLooper())
    private val scenarioBytes: ByteArray by lazy {
        assets.open("bench/standard_session_v1.json").use { it.readBytes() }
    }
    private val scenario: JSONObject by lazy { JSONObject(String(scenarioBytes, Charsets.UTF_8)) }

    private var recorder: BenchRecorder? = null
    private var startedUtc = ""
    private var batteryStart = 0
    private var chargingStart = false
    private var deviations: List<String> = emptyList()
    private var lastFile: File? = null

    private val tick =
        object : Runnable {
            override fun run() {
                val rec = recorder ?: return
                rec.samples += readSample(rec.elapsedS())
                val durationS = scenario.getInt("duration_s")
                if (rec.elapsedS() >= durationS) {
                    finish(completed = true)
                    return
                }
                val left = durationS - rec.elapsedS().toInt()
                status.text = "Sessão em andamento. Faltam $left s. Não use outros apps."
                handler.postDelayed(this, SAMPLE_INTERVAL_MS)
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_bench)
        status = findViewById(R.id.bench_status)
        ignoreProtocol = findViewById(R.id.bench_ignore_protocol)
        startButton = findViewById(R.id.bench_start)
        exportButton = findViewById(R.id.bench_export)

        val battery = readBattery()
        val minutes = scenario.getInt("duration_s") / SECONDS_PER_MINUTE
        status.text = "Cenário ${scenario.getString("id")}, $minutes min.\n" +
            "Bateria agora: ${battery.pct}%, carregando: ${battery.charging}.\n" +
            "Antes de iniciar: modo avião, brilho fixo, sem outros apps, 10 min em repouso."
        startButton.setOnClickListener { startSession() }
        exportButton.setOnClickListener { exportLast() }
    }

    override fun onDestroy() {
        handler.removeCallbacks(tick)
        BenchHooks.recorder = null
        super.onDestroy()
    }

    private fun startSession() {
        val battery = readBattery()
        val problems = BenchProtocol.startProblems(battery.pct, battery.charging)
        if (problems.isNotEmpty() && !ignoreProtocol.isChecked) {
            status.text = "Não iniciado:\n" + problems.joinToString("\n")
            return
        }
        deviations = if (problems.isEmpty()) emptyList() else listOf("start: " + problems.joinToString("; "))
        batteryStart = battery.pct
        chargingStart = battery.charging
        startedUtc = DateTimeFormatter.ISO_INSTANT.format(Instant.now())

        val t0 = SystemClock.elapsedRealtimeNanos()
        val rec = BenchRecorder({ SystemClock.elapsedRealtimeNanos() }, t0)
        recorder = rec
        BenchHooks.recorder = rec
        rec.mark("session_start")
        startButton.isEnabled = false
        exportButton.isEnabled = false
        handler.post(tick)
    }

    private fun finish(completed: Boolean) {
        val rec = recorder ?: return
        handler.removeCallbacks(tick)
        rec.mark("session_done")
        BenchHooks.recorder = null
        recorder = null

        val info = appInfo()
        val meta =
            BenchExportMeta(
                packageName = packageName,
                versionName = info.first,
                versionCode = info.second,
                buildType = BuildConfig.BUILD_TYPE,
                gitCommit = BuildConfig.GIT_COMMIT,
                deviceModel = Build.MODEL,
                android = Build.VERSION.RELEASE,
                sdk = Build.VERSION.SDK_INT,
                chip = chipName(),
                ramGb = ramGb(),
                scenarioId = scenario.getString("id"),
                scenarioSha256 = sha256Hex(scenarioBytes),
                scenarioDurationS = scenario.getInt("duration_s"),
                startedUtc = startedUtc,
                durationS = rec.elapsedS(),
                completed = completed,
                batteryStartPct = batteryStart,
                chargingAtStart = chargingStart,
                deviations = deviations,
            )
        val json = buildExportJson(meta, rec.snapshotSamples(), rec.snapshotMarkers())
        val stamp =
            DateTimeFormatter
                .ofPattern("yyyyMMdd'T'HHmmss'Z'")
                .withZone(ZoneOffset.UTC)
                .format(Instant.now())
        val file = File(File(filesDir, "bench").apply { mkdirs() }, "caso-bench_$stamp.json")
        file.writeText(json, Charsets.UTF_8)
        lastFile = file

        status.text = (if (completed) "Sessão completa." else "Sessão interrompida.") +
            " Arquivo salvo: ${file.name}. Exporte e envie ao PC. Repita a sessão 3 vezes."
        startButton.isEnabled = true
        exportButton.isEnabled = true
    }

    private fun exportLast() {
        val file = lastFile ?: return
        val uri = FileProvider.getUriForFile(this, "$packageName.benchfiles", file)
        val send =
            Intent(Intent.ACTION_SEND).apply {
                type = "application/json"
                putExtra(Intent.EXTRA_STREAM, uri)
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
        startActivity(Intent.createChooser(send, "Enviar arquivo da bancada"))
    }

    private fun readSample(tS: Double): BenchSample {
        val mem = Debug.MemoryInfo()
        Debug.getMemoryInfo(mem)
        val battery = readBattery()
        return BenchSample(
            tS = tS,
            pssKb = mem.totalPss,
            batteryPct = battery.pct,
            tempC = battery.tempC,
            charging = battery.charging,
        )
    }

    private data class BatteryReading(
        val pct: Int,
        val tempC: Double,
        val charging: Boolean,
    )

    private fun readBattery(): BatteryReading {
        val intent = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = intent?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = intent?.getIntExtra(BatteryManager.EXTRA_SCALE, PERCENT) ?: PERCENT
        val batteryStatus = intent?.getIntExtra(BatteryManager.EXTRA_STATUS, -1) ?: -1
        val tenths = intent?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0
        return BatteryReading(
            pct = if (level < 0 || scale <= 0) -1 else level * PERCENT / scale,
            tempC = tenths / TENTHS_PER_DEGREE,
            charging =
                batteryStatus == BatteryManager.BATTERY_STATUS_CHARGING ||
                    batteryStatus == BatteryManager.BATTERY_STATUS_FULL,
        )
    }

    @Suppress("DEPRECATION")
    private fun appInfo(): Pair<String, Int> {
        val info = packageManager.getPackageInfo(packageName, 0)
        return Pair(info.versionName ?: "unknown", info.versionCode)
    }

    private fun chipName(): String {
        val newer = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
        return if (newer) Build.SOC_MODEL else Build.HARDWARE
    }

    private fun ramGb(): Double {
        val info = ActivityManager.MemoryInfo()
        (getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
        return Math.round(info.totalMem / BYTES_PER_GIB * GB_ROUNDING) / GB_ROUNDING
    }

    companion object {
        private const val SAMPLE_INTERVAL_MS = 10_000L
        private const val SECONDS_PER_MINUTE = 60
        private const val PERCENT = 100
        private const val TENTHS_PER_DEGREE = 10.0
        private const val BYTES_PER_GIB = 1024.0 * 1024.0 * 1024.0
        private const val GB_ROUNDING = 10.0
    }
}
