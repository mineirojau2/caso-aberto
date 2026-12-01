package dev.imaginarium.spike.pipeline

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.media.AudioTrack
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import dev.imaginarium.spike.stt.WavReader
import java.util.concurrent.Executors

/**
 * First conversation pipeline on the phone: speak (microphone, or the bundled test clip),
 * transcribe, answer with Qwen, and say the answer with Piper. Heavy work runs on one worker thread.
 */
class PipelineActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var result: TextView
    private lateinit var downloadButton: Button
    private lateinit var clipButton: Button
    private lateinit var micButton: Button

    private val worker = Executors.newSingleThreadExecutor()
    private val pipeline by lazy { ConversationPipeline(this) }
    private var track: AudioTrack? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val pad = dp(PADDING_DP)
        val layout =
            LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(pad, pad, pad, pad)
            }
        status = TextView(this).apply { textSize = TEXT_SP }
        result = TextView(this).apply { textSize = TEXT_SP }
        downloadButton =
            Button(this).apply {
                text = "Baixar modelos (cerca de 620 MB, uma vez)"
                setOnClickListener { downloadModels() }
            }
        clipButton =
            Button(this).apply {
                text = "Conversar com o áudio de teste"
                setOnClickListener { runTurn { WavReader.readPcm16Asset(assets, TEST_CLIP) } }
            }
        micButton =
            Button(this).apply {
                text = "Falar por $RECORD_SECONDS s e conversar"
                setOnClickListener { talkWithMicrophone() }
            }
        listOf(status, downloadButton, clipButton, micButton, result).forEach(layout::addView)
        setContentView(layout)
        refresh()
    }

    override fun onDestroy() {
        worker.execute { pipeline.close() }
        worker.shutdown()
        track?.release()
        super.onDestroy()
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray,
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQUEST_MIC && grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) {
            talkWithMicrophone()
        } else if (requestCode == REQUEST_MIC) {
            result.text = "Sem permissão de microfone. Use o áudio de teste."
        }
    }

    private fun refresh() {
        val ready = pipeline.modelsReady()
        status.text = if (ready) "Modelos prontos" else "Modelos ainda não baixados"
        downloadButton.isEnabled = !ready
        clipButton.isEnabled = ready
        micButton.isEnabled = ready
    }

    private fun setBusy(busy: Boolean) {
        clipButton.isEnabled = !busy && pipeline.modelsReady()
        micButton.isEnabled = !busy && pipeline.modelsReady()
        downloadButton.isEnabled = !busy && !pipeline.modelsReady()
    }

    private fun downloadModels() {
        setBusy(true)
        status.text = "Baixando modelos... (não feche o app)"
        worker.execute {
            val outcome = runCatching { pipeline.downloadModels() }
            runOnUiThread {
                status.text =
                    outcome.fold(
                        onSuccess = { "Modelos baixados e verificados" },
                        onFailure = { "Falha no download: ${it.message}" },
                    )
                refresh()
            }
        }
    }

    private fun talkWithMicrophone() {
        val granted = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        if (!granted) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), REQUEST_MIC)
            return
        }
        runTurn { Microphone.recordSeconds(RECORD_SECONDS) }
    }

    /** Runs one turn with the speech from [speech], then plays the reply and shows every stage. */
    private fun runTurn(speech: () -> FloatArray) {
        setBusy(true)
        result.text = "Ouvindo, pensando e falando..."
        worker.execute {
            val outcome =
                runCatching {
                    val turn = pipeline.converse(speech())
                    if (turn.reply.isEmpty()) return@runCatching Playback(turn, null)
                    Playback(turn, Speaker.play(turn.samples, turn.sampleRate))
                }
            runOnUiThread {
                result.text = outcome.fold(onSuccess = { describe(it) }, onFailure = { "Erro: ${it.message}" })
                outcome.getOrNull()?.let { playback ->
                    track?.release()
                    track = playback.track
                }
                setBusy(false)
                refresh()
            }
        }
    }

    private fun describe(playback: Playback): String {
        val turn = playback.turn
        if (turn.reply.isEmpty()) {
            return "Não ouvi fala, só ruído: \"${turn.transcript}\". Fale mais perto do aparelho e tente de novo."
        }
        return "Você disse: ${turn.transcript}\n\n" +
            "Resposta: ${turn.reply}\n\n" +
            "[carga dos modelos: ${turn.loadMs} ms (0 = já carregados)]\n" +
            "[transcrição: ${turn.sttMs} ms, resposta: ${turn.llmMs} ms, voz: ${turn.ttsMs} ms]"
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private class Playback(
        val turn: ConversationPipeline.Turn,
        val track: AudioTrack?,
    )

    private companion object {
        const val TEST_CLIP = "ref_pt_01.wav"
        const val RECORD_SECONDS = 5
        const val REQUEST_MIC = 1
        const val PADDING_DP = 16
        const val TEXT_SP = 16f
    }
}
