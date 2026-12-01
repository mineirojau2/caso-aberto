package dev.imaginarium.sample.dialogue

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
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
import dev.imaginarium.dialogue.parseCaseDocument
import java.io.File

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
            val doc = loadCase()
            val model = modelFile()
            val llama = LlamaMouth.loadOrNull(model.absolutePath)
            runOnUiThread { start(doc, llama, model) }
        }.start()
    }

    override fun onDestroy() {
        (mouth as? LlamaMouth)?.close()
        super.onDestroy()
    }

    private fun loadCase(): CaseDocument =
        assets.open("dialogue/case_seed3.json").bufferedReader(Charsets.UTF_8).use { parseCaseDocument(it.readText()) }

    private fun modelFile(): File {
        val dir = getExternalFilesDir(null) ?: filesDir
        return File(File(dir, "models"), "qwen2.5-0.5b-instruct-q4_k_m.gguf")
    }

    private fun start(doc: CaseDocument, llama: LlamaMouth?, model: File) {
        spec = doc.spec
        questions = doc.questions.map { Question(it.who, it.minutes) }
        mouth = llama
        loop = DialogueLoop(doc.spec, llama)
        logFile = File(File(filesDir, "turns").apply { mkdirs() }, "case%05d.jsonl".format(doc.spec.seed))
        val boca = if (llama != null) {
            "Boca: ${llama.name}"
        } else {
            "Boca: modo controle, sem modelo. Coloque o arquivo em ${model.absolutePath} para usar o Qwen."
        }
        status.text = "SAMPLE. $boca"
        transcript.text = "Caso: ${doc.spec.setting.place}, ${doc.spec.setting.rooms.size} cômodos. " +
            "Suspeitos: ${doc.spec.characters.joinToString { displayName(it.id) }}.\n" +
            "Pergunte a cada um onde estava às ${formatMinutes(questions.first().minutes)}."
        questions.forEachIndexed { index, question ->
            val button = Button(this).apply {
                text = "Perguntar a ${displayName(question.who)}"
                setOnClickListener { ask(index) }
            }
            askButtons.add(button)
            askArea.addView(button, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        setAskEnabled(true)
    }

    private fun ask(index: Int) {
        val loop = loop ?: return
        if (busy || index != nextIndex) return
        busy = true
        setAskEnabled(false)
        val question = questions[index]
        val who = displayName(question.who)
        append("\nVocê: ${questionText(question)} ($who)")
        Thread {
            val turns = loop.playCase(listOf(question), startIndex = index)
            val turn = turns.first()
            logFile?.appendText(encodeTurn(turn.record) + "\n", Charsets.UTF_8)
            runOnUiThread {
                val note = if (turn.diagnostics.fallbackUsed) " [texto de controle]" else ""
                append("$who: ${turn.record.reply_text}$note")
                nextIndex++
                busy = false
                if (nextIndex == questions.size) showReveal() else setAskEnabled(true)
            }
        }.start()
    }

    private fun showReveal() {
        val spec = spec ?: return
        val lies = spec.planned_lies.joinToString("; ") { lie ->
            "${displayName(lie.by)} mentiu (${lie.reason})"
        }
        append(
            "\nFim do caso. O culpado era ${displayName(spec.culprit)}. " +
                "Mentiras reveladas: $lies. Escolha a próxima partida em breve.",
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
        (transcript.parent as? ScrollView)?.fullScroll(android.view.View.FOCUS_DOWN)
    }

    private fun buildLayout() {
        status = TextView(this).apply { textSize = 14f; setTextColor(Color.DKGRAY) }
        transcript = TextView(this).apply { textSize = 18f; setTextColor(Color.BLACK) }
        askArea = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(this).apply { addView(transcript) }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(32, 32, 32, 32)
            addView(status)
            addView(scroll, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
            addView(askArea)
        }
        setContentView(root)
    }

    private fun displayName(id: String): String =
        id.replace('_', ' ').split(' ').joinToString(" ") { part -> part.replaceFirstChar { it.uppercase() } }

    private fun formatMinutes(minutes: Int): String = "%02d:%02d".format(minutes / 60, minutes % 60)

    private fun questionText(question: Question): String = "Onde você estava às ${formatMinutes(question.minutes)}?"
}
