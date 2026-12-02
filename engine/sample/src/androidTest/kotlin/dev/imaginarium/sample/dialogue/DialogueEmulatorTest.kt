package dev.imaginarium.sample.dialogue

import android.os.SystemClock
import android.util.Log
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import dev.imaginarium.dialogue.DialogueLoop
import org.junit.Assert.assertEquals
import org.junit.Assert.fail
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Functional checks of the text interrogation on an Android EMULATOR (CI only).
 *
 * Every log line starts with "EMULATOR". These prove that the screen plays a case to the reveal.
 * They are NOT performance measurements (CLAUDE.md rule 1). The emulator has no on-phone model,
 * so the Boca is the template control there; the screen says so and the test does not assume a model.
 */
@RunWith(AndroidJUnit4::class)
class DialogueEmulatorTest {
    @Test
    fun caseAssetReplaysTheExportedControlReplies() {
        val doc = readCaseAsset(InstrumentationRegistry.getInstrumentation().targetContext)
        val turns = DialogueLoop(doc.spec, null).playCase(doc.questions)
        assertEquals(doc.controlReplies, turns.map { it.record.replyText })
        log("case asset replayed: ${turns.size} turns match the export")
    }

    @Test
    fun textInterrogationPlaysToTheReveal() {
        ActivityScenario.launch(DialogueActivity::class.java).use { scenario ->
            val doc = readCaseAsset(InstrumentationRegistry.getInstrumentation().targetContext)
            waitUntil(scenario, "the status line") { texts -> texts.any { it.startsWith("SAMPLE.") } }
            doc.questions.forEachIndexed { index, question ->
                scenario.onActivity { activity -> askButtons(activity)[index].performClick() }
                val marker = "${displayName(question.who)}: "
                waitUntil(scenario, "the reply from ${displayName(question.who)}") { texts ->
                    texts.any { it.contains(marker) }
                }
            }
            waitUntil(scenario, "the reveal") { texts -> texts.any { it.contains("Fim do caso") } }
            log("text case played to the reveal: ${doc.questions.size} questions")
        }
    }

    private fun askButtons(activity: DialogueActivity): List<Button> =
        allViews(activity.window.decorView)
            .filterIsInstance<Button>()

    private fun waitUntil(
        scenario: ActivityScenario<DialogueActivity>,
        description: String,
        condition: (List<String>) -> Boolean,
    ) {
        val deadline = SystemClock.uptimeMillis() + TIMEOUT_MS
        while (true) {
            var met = false
            scenario.onActivity { activity -> met = condition(visibleTexts(activity.window.decorView)) }
            if (met) return
            if (SystemClock.uptimeMillis() > deadline) fail("timed out waiting for $description")
            SystemClock.sleep(POLL_MS)
        }
    }

    private fun visibleTexts(root: View): List<String> =
        allViews(root)
            .filterIsInstance<TextView>()
            .map { it.text.toString() }

    private fun allViews(root: View): List<View> {
        val views = mutableListOf(root)
        if (root is ViewGroup) {
            for (index in 0 until root.childCount) views.addAll(allViews(root.getChildAt(index)))
        }
        return views
    }

    private fun log(message: String) {
        Log.i(TAG, message)
    }

    private companion object {
        const val TAG = "EMULATOR"
        const val TIMEOUT_MS = 60_000L
        const val POLL_MS = 200L
    }
}
