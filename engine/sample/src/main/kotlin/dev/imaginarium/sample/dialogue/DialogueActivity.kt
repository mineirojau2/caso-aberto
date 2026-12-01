package dev.imaginarium.sample.dialogue

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import dev.imaginarium.dialogue.CaseDocument
import dev.imaginarium.dialogue.CaseSpec
import dev.imaginarium.dialogue.DialogueLoop
import dev.imaginarium.dialogue.Mouth
import dev.imaginarium.dialogue.Question
import dev.imaginarium.dialogue.encodeTurn
import java.io.File

private const val PADDING_PX = 32
private const val STATUS_TEXT_SP = 14f
private const val TRANSCRIPT_TEXT_SP = 18f
private const val TRANSCRIPT_WEIGHT = 1f
private const val MODEL_FILE = "qwen2.5-0.5b-instruct-q4_k_m.gguf"

/**
 * Text interrogation of one case (Phase 4, SAMPLE). Mente rules and reply checks run in
 * dialogue-core. The Boca is the on-phone model when the file is present, otherwise the template
 * control, and the screen says which one is in use. Turn records go to a local JSONL file.
 */
class DialogueActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var transcript: TextView
    private lateinit var askArea: LinearLayout
    private val askButtons = mutableListOf<Button>()

    private var spec: CaseSpec? = null
    private var questions: List<Question> = emptyList()
    private var mouth: Mouth? = null
    private var loop: DialogueLoop? = null
    private var nextIndex = 0
    private var busy = false
    private var logFile: File? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildLayout()
        Thread {
            val doc = readCaseAsset(this)
            val model = modelFile()
            val result = LlamaMouth.load(model.absolutePath)
            runOnUiThread { start(doc, result, model) }
        }.start()
    }

    override fun onDestroy() {
        (mouth as? LlamaMouth)?.close()
        super.onDestroy()
    }

    private fun modelFile(): File {
        val dir = getExternalFilesDir(null) ?: filesDir
        return File(File(dir, "models"), MODEL_FILE)
    }

    private fun start(
        doc: CaseDocument,
        result: LlamaMouth.LoadResult,
        model: File,
    ) {
        val llama = (result as? LlamaMouth.LoadResult.Loaded)?.mouth
        spec = doc.spec
        questions = doc.questions.map { Question(it.who, it.minutes) }
        mouth = llama
        loop = DialogueLoop(doc.spec, llama)
        logFile = File(File(filesDir, "turns").apply { mkdirs() }, "case%05d.jsonl".format(doc.spec.seed))
        status.text = "SAMPLE. " + bocaStatus(result, model)
        transcript.text = "Caso: ${doc.spec.setting.place}, ${doc.spec.setting.rooms.size} cômodos. " +
            "Suspeitos: ${doc.spec.characters.joinToString { displayName(it.id) }}.\n" +
            "Pergunte a cada um onde estava às ${questionLabel(questions.first()).substringAfter("às ").trimEnd('?')}."
        questions.forEachIndexed { index, question ->
            val button =
                Button(this).apply {
                    text = "Perguntar a ${displayName(question.who)}"
                    setOnClickListener { ask(index) }
                }
            askButtons.add(button)
            askArea.addView(
                button,
                ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT),
            )
        }
        setAskEnabled(true)
    }

    private fun bocaStatus(
        result: LlamaMouth.LoadResult,
        model: File,
    ): String =
        when (result) {
            is LlamaMouth.LoadResult.Loaded -> "Boca: ${result.mouth.name}"
            is LlamaMouth.LoadResult.Unavailable ->
                "Boca: modo controle, sem modelo (${result.reason}). Arquivo esperado: ${model.absolutePath}"
        }

    private fun ask(index: Int) {
        val loop = loop ?: return
        if (busy || index != nextIndex) return
        busy = true
        setAskEnabled(false)
        val question = questions[index]
        val who = displayName(question.who)
        append("\nVocê: ${questionLabel(question)} ($who)")
        Thread {
            val turn = loop.playCase(listOf(question), startIndex = index).first()
            logFile?.appendText(encodeTurn(turn.record) + "\n", Charsets.UTF_8)
            runOnUiThread {
                val note = if (turn.diagnostics.fallbackUsed) " [texto de controle]" else ""
                append("$who: ${turn.record.replyText}$note")
                nextIndex++
                busy = false
                if (nextIndex == questions.size) showReveal() else setAskEnabled(true)
            }
        }.start()
    }

    private fun showReveal() {
        val spec = spec ?: return
        val lies =
            spec.plannedLies.joinToString("; ") { lie ->
                "${displayName(lie.by)} mentiu (${lie.reason})"
            }
        append(
            "\nFim do caso. O culpado era ${displayName(spec.culprit)}. " +
                "Mentiras reveladas: $lies.",
        )
        setAskEnabled(false)
    }

    private fun setAskEnabled(enabled: Boolean) {
        askButtons.forEachIndexed { index, button ->
            button.isEnabled = enabled && index == nextIndex
        }
    }

    private fun append(line: String) {
        transcript.append("\n$line")
        (transcript.parent as? ScrollView)?.fullScroll(View.FOCUS_DOWN)
    }

    private fun buildLayout() {
        status =
            TextView(this).apply {
                textSize = STATUS_TEXT_SP
                setTextColor(Color.DKGRAY)
            }
        transcript =
            TextView(this).apply {
                textSize = TRANSCRIPT_TEXT_SP
                setTextColor(Color.BLACK)
            }
        askArea = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(this).apply { addView(transcript) }
        val root =
            LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(PADDING_PX, PADDING_PX, PADDING_PX, PADDING_PX)
                addView(status)
                addView(scroll, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, TRANSCRIPT_WEIGHT))
                addView(askArea)
            }
        setContentView(root)
    }
}
