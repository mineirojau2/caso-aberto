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

/**
 * VAD spike: listens through the microphone for the standard duration, runs Silero VAD on every
 * 32 ms frame, and records each speech endpoint as an `end_of_speech` marker. It also records the
 * inference time of every frame. The file uses the same format as the bench, with a `spike` block.
 */
class VadSpikeActivity : Activity() {
    private lateinit var status: TextView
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

    // Written by the audio thread, read on the main thread after the thread has stopped.
    private val frameMs = ArrayList<Double>()
    private var overBudget = 0
    private var segments = 0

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
                status.text = "Spike em andamento. Faltam $left s. Fale e fique em silêncio alternadamente."
                handler.postDelayed(this, SAMPLE_INTERVAL_MS)
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_vad_spike)
        status = findViewById(R.id.vad_status)
        ignoreProtocol = findViewById(R.id.vad_ignore_protocol)
        startButton = findViewById(R.id.vad_start)
        exportButton = findViewById(R.id.vad_export)

        val battery = SpikeDevice.readBattery(this)
        status.text = "Spike VAD (Silero, MIT). Bateria agora: ${battery.pct}%, carregando: ${battery.charging}.\n" +
            "Antes de iniciar: modo avião, brilho fixo, sem outros apps, 10 min em repouso."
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
            segments = 0
        }
        val t0 = SystemClock.elapsedRealtimeNanos()
        val rec = BenchRecorder({ SystemClock.elapsedRealtimeNanos() }, t0)
        recorder = rec
        BenchHooks.recorder = rec
        rec.mark("session_start")
        running = true
        startButton.isEnabled = false
        exportButton.isEnabled = false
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

    /** Runs VAD on one frame, records timing and endpoints, and returns the turn number after it. */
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
        return when (machine.onFrame(probability)) {
            is VadEvent.SpeechStart -> {
                rec.mark("speech_start", turn + 1)
                turn
            }
            is VadEvent.SpeechEnd -> {
                synchronized(this) { segments++ }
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
        val (times, over, count) = synchronized(this) { Triple(frameMs.toList(), overBudget, segments) }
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
        private const val REQUEST_RECORD_AUDIO = 1
        private const val SAMPLE_INTERVAL_MS = 10_000L
        private const val WORKER_JOIN_MS = 3_000L
        private const val FRAME_MS = 32.0
        private const val P90_PERCENT = 90.0
        private const val JSON_DECIMALS = 3
        private const val NANOS_PER_MS = 1_000_000.0
        private const val BYTES_PER_SAMPLE = 2
        private const val FRAME_BUFFERS = 4
    }
}

private const val PCM_SCALE = 32768f

/** Converts 16-bit PCM to floats in [-1, 1), the input range Silero VAD expects. */
private fun toFloats(
    pcm: ShortArray,
    floats: FloatArray,
) {
    for (k in pcm.indices) floats[k] = pcm[k] / PCM_SCALE
}
