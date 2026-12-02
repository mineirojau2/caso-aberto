package dev.imaginarium.sample.mind

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.widget.Button
import android.widget.CheckBox
import android.widget.TextView
import androidx.core.content.FileProvider
import dev.imaginarium.mind.learner.Clock
import dev.imaginarium.mind.learner.EpisodeOutcome
import dev.imaginarium.mind.learner.EpisodeStep
import dev.imaginarium.mind.learner.LearnResult
import dev.imaginarium.mind.learner.LearnerConfig
import dev.imaginarium.mind.learner.MindLearner
import dev.imaginarium.mind.learner.PolicyNet
import dev.imaginarium.sample.R
import java.io.File
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.random.Random

/**
 * Test screen for the on-device learner (Phase 6). It plays simulated games on the phone, one
 * update per game, and writes the numbers of CLAUDE.md section 9. Every file is marked SYNTHETIC.
 *
 * The learner is enabled here on purpose, for this test only. The learner's own default stays off.
 */
class MindLearnerActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var idleBox: CheckBox
    private lateinit var startButton: Button
    private lateinit var stopButton: Button
    private lateinit var shareButton: Button
    private val running = AtomicBoolean(false)
    private val ui = Handler(Looper.getMainLooper())
    private var lastFiles: Pair<File, File>? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_mind_learner)
        status = findViewById(R.id.status)
        idleBox = findViewById(R.id.idle_box)
        startButton = findViewById(R.id.start)
        stopButton = findViewById(R.id.stop)
        shareButton = findViewById(R.id.share)
        startButton.setOnClickListener { startSession() }
        stopButton.setOnClickListener { running.set(false) }
        shareButton.setOnClickListener { shareFiles() }
        findViewById<Button>(R.id.reset).setOnClickListener { resetLearning() }
        status.text = "Pronto. Conecte o carregador, marque \"ocioso\" e inicie a sessão."
    }

    override fun onDestroy() {
        running.set(false)
        super.onDestroy()
    }

    private fun startSession() {
        if (!running.compareAndSet(false, true)) return
        startButton.isEnabled = false
        stopButton.isEnabled = true
        shareButton.isEnabled = false
        val idle = idleBox.isChecked
        Thread({ runSession(idle) }, "mind-learner-session").start()
    }

    private fun runSession(idle: Boolean) {
        val shipped = PolicyNet.fromJson(assets.open(POLICY_ASSET).bufferedReader().use { it.readText() })
        val saved = savedPolicy()
        val learner = MindLearner(
            shipped = shipped,
            config = TEST_CONFIG,
            conditions = BatteryConditions(this, idle),
            clock = Clock { SystemClock.elapsedRealtime() },
            initial = saved ?: shipped,
        )
        val report = MindLearnerReport(this, POLICY_ASSET, TEST_CONFIG, idle, SEED)
        val rng = Random(SEED)
        val startedNs = System.nanoTime()
        var nextSampleS = 0.0
        post("Sessão iniciada. Pesos: ${if (saved != null) "aprendidos antes" else "iniciais"}.")

        while (running.get() && elapsedS(startedNs) < SESSION_S) {
            val tS = elapsedS(startedNs)
            if (tS >= nextSampleS) {
                report.sample(tS)
                nextSampleS = tS + SAMPLE_EVERY_S
            }
            val (result, ms) = playGame(learner, rng)
            report.game(tS, result, ms)
            post(report.summaryLine())
            Thread.sleep(GAME_EVERY_MS)
        }
        report.sample(elapsedS(startedNs))
        val files = report.finish(learner.exportJson())
        lastFiles = files
        running.set(false)
        post("Sessão terminada. Arquivos: ${files.first.name} e ${files.second.name}. ${report.summaryLine()}")
        ui.post {
            startButton.isEnabled = true
            stopButton.isEnabled = false
            shareButton.isEnabled = true
        }
    }

    /** One simulated game: random culprit answers from the current policy, then one learning step. */
    private fun playGame(learner: MindLearner, rng: Random): Pair<LearnResult, Double> {
        val dim = learner.policy().inputDim
        val steps = List(STEPS_PER_GAME) {
            val x = DoubleArray(dim) { rng.nextDouble() }
            EpisodeStep(x, learner.respond(x, rng))
        }
        val won = rng.nextDouble() < P_DETECTIVE_WINS
        val early = rng.nextDouble() < P_CAUGHT_EARLY
        val impossible = rng.nextDouble() < P_IMPOSSIBLE
        val t0 = System.nanoTime()
        val result = learner.learn(EpisodeOutcome(steps, won, early, impossible))
        val ms = (System.nanoTime() - t0) / NANOS_PER_MS
        return Pair(result, ms)
    }

    private fun savedPolicy(): PolicyNet? {
        val file = File(File(filesDir, "mind"), "learned_policy.json")
        return if (file.exists()) PolicyNet.fromJson(file.readText()) else null
    }

    private fun resetLearning() {
        if (running.get()) return
        File(File(filesDir, "mind"), "learned_policy.json").delete()
        status.text = "Aprendizado apagado. A próxima sessão começa dos pesos iniciais."
    }

    private fun shareFiles() {
        val (raw, summary) = lastFiles ?: return
        val uris = arrayListOf(uriFor(raw), uriFor(summary))
        val send = Intent(Intent.ACTION_SEND_MULTIPLE).apply {
            type = "text/plain"
            putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        startActivity(Intent.createChooser(send, "Enviar arquivos da sessão"))
    }

    private fun uriFor(file: File): Uri =
        FileProvider.getUriForFile(this, "$packageName.benchfiles", file)

    private fun post(text: String) {
        ui.post { status.text = text }
    }

    private fun elapsedS(startedNs: Long): Double = (System.nanoTime() - startedNs) / NANOS_PER_S

    private companion object {
        const val POLICY_ASSET = "mind/SYNTHETIC_SAMPLE_phase6gen_policy.json"
        const val SEED = 20261202
        const val SESSION_S = 30.0 * 60.0
        const val SAMPLE_EVERY_S = 10.0
        const val GAME_EVERY_MS = 2_000L
        const val STEPS_PER_GAME = 10
        const val P_DETECTIVE_WINS = 0.5
        const val P_CAUGHT_EARLY = 0.1
        const val P_IMPOSSIBLE = 0.05
        const val NANOS_PER_MS = 1_000_000.0
        const val NANOS_PER_S = 1_000_000_000.0

        /**
         * Test config: learner on, limits set so the whole 30-minute session can run. The product
         * default (2 s of update time per session) is not used here, so the measurement is not cut.
         */
        val TEST_CONFIG = LearnerConfig(
            enabled = true,
            maxUpdatesPerSession = Int.MAX_VALUE,
            maxUpdateMillisPerSession = 30L * 60L * 1000L,
        )
    }
}
