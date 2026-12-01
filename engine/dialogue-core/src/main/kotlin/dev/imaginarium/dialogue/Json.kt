package dev.imaginarium.dialogue

import kotlinx.serialization.json.Json

private val json = Json { ignoreUnknownKeys = true }

/** Reads a case document exported by export_case.py. */
fun parseCaseDocument(text: String): CaseDocument = json.decodeFromString(CaseDocument.serializer(), text)

/** One TurnRecord as a JSON line (schema 0.1). */
fun encodeTurn(record: TurnRecord): String = json.encodeToString(TurnRecord.serializer(), record)
