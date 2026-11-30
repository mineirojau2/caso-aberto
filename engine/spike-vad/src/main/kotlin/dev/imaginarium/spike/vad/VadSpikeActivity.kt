package dev.imaginarium.spike.vad

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.Bundle
import android.os.Debug
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.widget.Button
import android.widget.CheckBox
import android.widget.TextView
import androidx.core.content.FileProvider
import dev.imaginarium.sample.bench.BenchExportMeta
import dev.imaginarium.sample.bench.BenchHooks
import dev.imaginarium.sample.bench.BenchProtocol
import dev.imaginarium.sample.bench.BenchRecorder
import dev.imaginarium.sample.bench.BenchSample
import dev.imaginarium.sample.bench.buildExportJson
import dev.imaginarium.sample.bench.jsonNumber
import dev.imaginarium.sample.bench.median
import dev.imaginarium.sample.bench.percentile
import dev.imaginarium.sample.bench.sha256Hex
import org.json.JSONObject
import java.io.File
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import kotlin.math.max

/**
 * VAD spike: listens through the microphone for the standard duration, runs Silero VAD on every
 * 32 ms frame, and records each speech endpoint as an `end_of_speech` marker. It also records the
 * inference time of every frame. The file uses the same format as the bench, with a `spike` block.
 * The screen shows a live panel: countdown, speech and silence seconds, speech segments, and a level meter.
 */
class VadSpikeActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var panel: TextView
    private lateinit var meter: TextView
    private lateinit var ignoreProtocol: CheckBox
    private lateinit var startButton: Button
    private lateinit var exportButton: Button

    private val handler = Handler(Looper.getMainLooper())
    private val scenarioBytes: ByteArray by lazy {
        assets.open("bench/vad_spike_v1.json").use { it.readBytes() }
    }
    private val scenario: JSONObject by lazy { JSONObject(String(scenarioBytes, Charsets.UTF_8)) }
    private val modelBytes: ByteArray by lazy {
        assets.open("silero_vad.onnx").use { it.readBytes() }
    }

    private var recorder: BenchRecorder? = null
    private var worker: Thread? = null

    @Volatile private var running = false
    private var startedUtc = ""
    private var batteryStart = 0
    private var chargingStart = false
    private var deviations: List<String> = emptyList()
    private var lastFile: File? = null

    // Main thread only: tick counter (one tick per TICK_MS), meter level and last 10 s window.
    private var ticks = 0
    private var meterDb = MIN_DB
    private var lastWindow: VadLiveStats.Window? = null

    // Written by the audio thread, read on the main thread after the thread has stopped.
    private val frameMs = ArrayList<Double>()
    private var overBudget = 0

    // Replaced at the start of each session, before the audio thread starts.
    private var live = VadLiveStats()

    private val tick =
        object : Runnable {
            override fun run() {
                val rec = recorder ?: return
                val elapsed = rec.elapsedS()
                val durationS = scenario.getInt("duration_s")
                if (elapsed >= durationS) {
                    finish(completed = true)
                    return
                }
                meterDb = live.rollMeter() ?: meterDb
                if (ticks % TICKS_PER_SAMPLE == 0) {
                    rec.samples += readSample(elapsed)
                    lastWindow = live.rollWindow() ?: lastWindow
                    lastWindow?.let {
                        val level = jsonNumber(it.levelDbfs, DB_DECIMALS)
                        val prob = jsonNumber(it.maxProbability, PROB_DECIMALS)
                        Log.i(TAG, "janela 10 s: nível $level dBFS, prob máx $prob")
                    }
                }
                ticks++
                panel.text = panelText(durationS - elapsed.toInt(), live.totals(), lastWindow)
                meter.text = meterLine(meterDb)
                handler.postDelayed(this, TICK_MS)
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_vad_spike)
        status = findViewById(R.id.vad_status)
        panel = findViewById(R.id.vad_panel)
        meter = findViewById(R.id.vad_meter)
        ignoreProtocol = findViewById(R.id.vad_ignore_protocol)
        startButton = findViewById(R.id.vad_start)
        exportButton = findViewById(R.id.vad_export)

        val battery = SpikeDevice.readBattery(this)
        status.text = "Spike VAD (Silero, MIT). Bateria agora: ${battery.pct}%, carregando: ${battery.charging}.\n" +
            "Antes de iniciar: modo avião, brilho fixo, sem outros apps, 10 min em repouso."
        panel.text = "Pronto para iniciar."
        meter.text = meterLine(MIN_DB)
        startButton.setOnClickListener { startSession() }
        exportButton.setOnClickListener { exportLast() }
    }

    override fun onDestroy() {
        handler.removeCallbacks(tick)
        running = false
        BenchHooks.recorder = null
        super.onDestroy()
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray,
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            startSession()
        } else {
            status.text = "Permissão do microfone negada. Sem ela o spike não roda."
        }
    }

    private fun startSession() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), REQUEST_RECORD_AUDIO)
            return
        }
        val battery = SpikeDevice.readBattery(this)
        val problems = BenchProtocol.startProblems(battery.pct, battery.charging)
        if (problems.isNotEmpty() && !ignoreProtocol.isChecked) {
            status.text = "Não iniciado:\n" + problems.joinToString("\n")
            return
        }
        deviations = if (problems.isEmpty()) emptyList() else listOf("start: " + problems.joinToString("; "))
        batteryStart = battery.pct
        chargingStart = battery.charging
        startedUtc = DateTimeFormatter.ISO_INSTANT.format(Instant.now())

        synchronized(this) {
            frameMs.clear()
            overBudget = 0
        }
        live = VadLiveStats()
        ticks = 0
        meterDb = MIN_DB
        lastWindow = null
        val t0 = SystemClock.elapsedRealtimeNanos()
        val rec = BenchRecorder({ SystemClock.elapsedRealtimeNanos() }, t0)
        recorder = rec
        BenchHooks.recorder = rec
        rec.mark("session_start")
        running = true
        startButton.isEnabled = false
        exportButton.isEnabled = false
        status.text = "Spike em andamento. Fale e fique em silêncio alternadamente."
        worker = Thread({ audioLoop(rec) }, "vad-audio").apply { start() }
        handler.post(tick)
    }

    private fun audioLoop(rec: BenchRecorder) {
        val minBytes =
            AudioRecord.getMinBufferSize(
                SileroVad.SAMPLE_RATE.toInt(),
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
            )
        val bufferBytes = maxOf(minBytes, SileroVad.FRAME_SIZE * BYTES_PER_SAMPLE * FRAME_BUFFERS)
        val record =
            AudioRecord(
                MediaRecorder.AudioSource.VOICE_RECOGNITION,
                SileroVad.SAMPLE_RATE.toInt(),
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                bufferBytes,
            )
        val vad = SileroVad(modelBytes)
        val machine = VadStateMachine()
        val pcm = ShortArray(SileroVad.FRAME_SIZE)
        val floats = FloatArray(SileroVad.FRAME_SIZE)
        var turn = 0
        try {
            record.startRecording()
            while (running) {
                val read = record.read(pcm, 0, SileroVad.FRAME_SIZE)
                if (read < 0) break
                if (read == SileroVad.FRAME_SIZE) {
                    toFloats(pcm, floats)
                    turn = processFrame(vad, machine, rec, floats, turn)
                }
            }
        } finally {
            record.stop()
            record.release()
            vad.close()
        }
    }

    /** Runs VAD on one frame, records timing, levels and endpoints, and returns the turn number after it. */
    private fun processFrame(
        vad: SileroVad,
        machine: VadStateMachine,
        rec: BenchRecorder,
        floats: FloatArray,
        turn: Int,
    ): Int {
        val start = System.nanoTime()
        val probability = vad.probability(floats)
        val ms = (System.nanoTime() - start) / NANOS_PER_MS
        synchronized(this) {
            frameMs += ms
            if (ms > FRAME_MS) overBudget++
        }
        val event = machine.onFrame(probability)
        live.recordFrame(probability, floats, machine.inSpeech, event is VadEvent.SpeechEnd)
        return when (event) {
            is VadEvent.SpeechStart -> {
                rec.mark("speech_start", turn + 1)
                turn
            }
            is VadEvent.SpeechEnd -> {
                rec.mark("end_of_speech", turn + 1)
                turn + 1
            }
            null -> turn
        }
    }

    private fun finish(completed: Boolean) {
        val rec = recorder ?: return
        handler.removeCallbacks(tick)
        running = false
        worker?.join(WORKER_JOIN_MS)
        worker = null
        rec.mark("session_done")
        BenchHooks.recorder = null
        recorder = null

        val info = SpikeDevice.appInfo(this)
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
                chip = SpikeDevice.chipName(),
                ramGb = SpikeDevice.ramGb(this),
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
        val json = buildExportJson(meta, rec.snapshotSamples(), rec.snapshotMarkers(), spikeJson = spikeBlock())
        val stamp = DateTimeFormatter.ofPattern("yyyyMMdd'T'HHmmss'Z'").withZone(ZoneOffset.UTC).format(Instant.now())
        val file = File(File(filesDir, "bench").apply { mkdirs() }, "caso-bench_vad_$stamp.json")
        file.writeText(json, Charsets.UTF_8)
        lastFile = file

        status.text = (if (completed) "Spike completo." else "Spike interrompido.") +
            " Arquivo salvo: ${file.name}. Exporte e envie ao PC."
        startButton.isEnabled = true
        exportButton.isEnabled = true
    }

    private fun spikeBlock(): String {
        val times = synchronized(this) { frameMs.toList() }
        val over = synchronized(this) { overBudget }
        val count = live.totals().segments
        if (times.isEmpty()) return "{\"frames\": 0}"
        return "{" +
            "\"model\": \"silero_vad_v5\", " +
            "\"model_sha256\": \"${sha256Hex(modelBytes)}\", " +
            "\"model_license\": \"MIT\", " +
            "\"frame_ms\": $FRAME_MS, " +
            "\"frames\": ${times.size}, " +
            "\"infer_ms_median\": ${jsonNumber(median(times), JSON_DECIMALS)}, " +
            "\"infer_ms_p90\": ${jsonNumber(percentile(times, P90_PERCENT), JSON_DECIMALS)}, " +
            "\"infer_ms_max\": ${jsonNumber(times.maxOrNull() ?: 0.0, JSON_DECIMALS)}, " +
            "\"frames_over_budget\": $over, " +
            "\"speech_segments\": $count" +
            "}"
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
        startActivity(Intent.createChooser(send, "Enviar arquivo do spike"))
    }

    private fun readSample(tS: Double): BenchSample {
        val mem = Debug.MemoryInfo()
        Debug.getMemoryInfo(mem)
        val battery = SpikeDevice.readBattery(this)
        return BenchSample(
            tS = tS,
            pssKb = mem.totalPss,
            batteryPct = battery.pct,
            tempC = battery.tempC,
            charging = battery.charging,
        )
    }

    companion object {
        private const val TAG = "CasoVadSpike"
        private const val REQUEST_RECORD_AUDIO = 1
        private const val TICK_MS = 100L
        private const val TICKS_PER_SAMPLE = 100
        private const val WORKER_JOIN_MS = 3_000L
        private const val P90_PERCENT = 90.0
        private const val JSON_DECIMALS = 3
        private const val NANOS_PER_MS = 1_000_000.0
        private const val BYTES_PER_SAMPLE = 2
        private const val FRAME_BUFFERS = 4
    }
}

private const val FRAME_MS = 32.0
private const val MS_PER_S = 1000.0
private const val PCM_SCALE = 32768f
private const val MIN_DB = -90.0
private const val SILENCE_FLOOR_DB = -60.0
private const val METER_CELLS = 20
private const val DB_DECIMALS = 1
private const val PROB_DECIMALS = 3
private const val SECONDS_DECIMALS = 1

/** Converts 16-bit PCM to floats in [-1, 1), the input range Silero VAD expects. */
private fun toFloats(
    pcm: ShortArray,
    floats: FloatArray,
) {
    for (k in pcm.indices) floats[k] = pcm[k] / PCM_SCALE
}

/** Level bar from -90 to 0 dBFS, marked "sem áudio" below the silence floor. */
private fun meterLine(db: Double): String {
    val shown = max(db, MIN_DB)
    val filled = ((shown - MIN_DB) / -MIN_DB * METER_CELLS).toInt().coerceIn(0, METER_CELLS)
    val bar = "█".repeat(filled) + "·".repeat(METER_CELLS - filled)
    val state = if (db < SILENCE_FLOOR_DB) "sem áudio" else "captando áudio"
    return "Nível: ${jsonNumber(shown, 1)} dBFS  [$bar]  $state"
}

private fun panelText(
    remainingS: Int,
    totals: VadLiveStats.Totals,
    window: VadLiveStats.Window?,
): String {
    val windowText =
        window?.let {
            val level = jsonNumber(it.levelDbfs, DB_DECIMALS)
            val prob = jsonNumber(it.maxProbability, PROB_DECIMALS)
            "nível $level dBFS, prob máx $prob"
        }
            ?: "aguardando"
    val speechS = totals.speechFrames * FRAME_MS / MS_PER_S
    val silenceS = totals.silenceFrames * FRAME_MS / MS_PER_S
    return "Restante: $remainingS s\n" +
        "Fala: ${jsonNumber(speechS, SECONDS_DECIMALS)} s   Silêncio: ${jsonNumber(silenceS, SECONDS_DECIMALS)} s\n" +
        "Falas detectadas: ${totals.segments}\n" +
        "Últimos 10 s: $windowText"
}
