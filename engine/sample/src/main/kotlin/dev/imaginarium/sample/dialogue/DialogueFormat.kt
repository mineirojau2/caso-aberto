package dev.imaginarium.sample.dialogue

import android.content.Context
import dev.imaginarium.dialogue.CaseDocument
import dev.imaginarium.dialogue.Question
import dev.imaginarium.dialogue.formatTime
import dev.imaginarium.dialogue.parseCaseDocument

private const val CASE_ASSET = "dialogue/case_seed3.json"

/** Display helpers for the text screen (Portuguese text, ids shown as names). */
fun displayName(id: String): String =
    id.replace('_', ' ')
        .split(' ')
        .joinToString(" ") { part -> part.replaceFirstChar { it.uppercase() } }

fun questionLabel(question: Question): String = "Onde você estava às ${formatTime(question.minutes)}?"

/** The case bundled in the app assets (exported by export_case.py). */
fun readCaseAsset(context: Context): CaseDocument =
    context.assets.open(CASE_ASSET).bufferedReader(Charsets.UTF_8).use {
        parseCaseDocument(it.readText())
    }
