package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/verifier.py. The JSON Schema check of the Python verifier
// is not ported: the Kotlin generator builds the spec in memory, and the parity test covers its
// shape. Every other rule is checked the same way, with the same failure codes.

const val DUPLICATE_ID = "DUPLICATE_ID"
const val UNKNOWN_REF = "UNKNOWN_REF"
const val TIMELINE_DUPLICATE = "TIMELINE_DUPLICATE"
const val TIMELINE_TRAVEL = "TIMELINE_TRAVEL"
const val CRIME_EVENT = "CRIME_EVENT"
const val CULPRIT_UNKNOWN = "CULPRIT_UNKNOWN"
const val CULPRIT_NO_MOTIVE = "CULPRIT_NO_MOTIVE"
const val CULPRIT_NOT_AT_SCENE = "CULPRIT_NOT_AT_SCENE"
const val NOT_UNIQUE = "NOT_UNIQUE"
const val FACT_MALFORMED = "FACT_MALFORMED"
const val FACT_FALSE = "FACT_FALSE"
const val CLUE_UNKNOWN_ROOM = "CLUE_UNKNOWN_ROOM"
const val DISCOVERY_MISMATCH = "DISCOVERY_MISMATCH"
const val UNSOLVABLE = "UNSOLVABLE"
const val CULPRIT_CLEARED = "CULPRIT_CLEARED"
const val PATH_INVALID = "PATH_INVALID"
const val LIE_NOT_DETECTABLE = "LIE_NOT_DETECTABLE"

/** One broken rule: a stable code plus a message for people. */
data class Failure(val code: String, val message: String)

/** Outcome of [verifyCase]. [ok] is true only when no rule failed. */
data class VerifyResult(val failures: List<Failure>) {
    val ok: Boolean get() = failures.isEmpty()
    val codes: List<String> get() = failures.map { it.code }.toSortedSet().toList()
}

fun verifyCase(spec: WorldSpec): VerifyResult {
    val out = ArrayList<Failure>()
    checkReferences(spec, out)
    checkTimeline(spec, out)
    if (out.none { it.code == UNKNOWN_REF || it.code == CULPRIT_UNKNOWN || it.code == DUPLICATE_ID }) {
        val table = TruthTable(spec.timeline, spec.characters)
        checkTruth(spec, table, out)
        checkDiscovery(spec, out)
        checkSolvability(spec, table, out)
        checkLies(spec, out)
    }
    return VerifyResult(out)
}

private fun checkReferences(
    spec: WorldSpec,
    out: MutableList<Failure>,
) {
    val characters = spec.characters.map { it.id }.toSet()
    val rooms = spec.setting.rooms.toSet()
    if (characters.size != spec.characters.size) out += Failure(DUPLICATE_ID, "two characters share an id")
    if (spec.culprit !in characters) out += Failure(CULPRIT_UNKNOWN, "culprit ${spec.culprit} is not a character")
    for (event in spec.timeline) {
        if (event.who !in characters || event.where !in rooms) {
            out += Failure(UNKNOWN_REF, "timeline event $event names an unknown character or room")
        }
    }
    for (fact in spec.facts) {
        for (who in fact.knownBy) {
            if (who !in characters) out += Failure(UNKNOWN_REF, "fact ${fact.id} is known by unknown $who")
        }
    }
    for (clue in spec.clues) {
        if (clue.where !in rooms) out += Failure(CLUE_UNKNOWN_ROOM, "clue ${clue.id} is in unknown room ${clue.where}")
    }
    if (spec.setting.rooms.any { it !in ROOMS }) {
        out += Failure(UNKNOWN_REF, "setting uses a room outside the room catalogue")
    }
}

private fun checkTimeline(
    spec: WorldSpec,
    out: MutableList<Failure>,
) {
    val byWho = HashMap<String, MutableList<Pair<Int, String>>>()
    for (event in spec.timeline) {
        byWho.getOrPut(event.who) { ArrayList() } += Pair(parseTime(event.t), event.where)
    }
    for ((who, raw) in byWho) {
        val events = raw.sortedWith(compareBy({ it.first }, { it.second }))
        for ((prev, next) in events.zipWithNext()) {
            val (t0, r0) = prev
            val (t1, r1) = next
            if (t0 == t1) {
                out += Failure(TIMELINE_DUPLICATE, "$who has two events at the same time")
            } else if (r0 != r1 && t1 - t0 < MIN_TRAVEL_MINUTES) {
                out += Failure(TIMELINE_TRAVEL, "$who moves from $r0 to $r1 in under $MIN_TRAVEL_MINUTES min")
            }
        }
    }
}

private fun checkTruth(
    spec: WorldSpec,
    table: TruthTable,
    out: MutableList<Failure>,
) {
    val crimes = spec.timeline.filter { it.action.startsWith(CRIME_ACTION_PREFIX) }
    if (crimes.size != 1 || crimes[0].who != spec.culprit) {
        out += Failure(CRIME_EVENT, "expected one crime event by the culprit, found ${crimes.size}")
        return
    }
    val scene = crimes[0].where
    val crimeT = parseTime(crimes[0].t)
    val culprit = spec.culprit
    val motive = spec.characters.associate { it.id to it.motive }
    if (motive[culprit] == null) out += Failure(CULPRIT_NO_MOTIVE, "culprit $culprit has no motive")
    if (table.presence(culprit, crimeT) != scene) {
        out += Failure(CULPRIT_NOT_AT_SCENE, "culprit is not at the scene at the crime time")
    }
    val atScene = spec.characters.map { it.id }.filter { table.presence(it, crimeT) == scene }
    if (atScene != listOf(culprit)) {
        out += Failure(NOT_UNIQUE, "opportunity at the scene holds for $atScene, not only the culprit")
    }
    for (fact in spec.facts) {
        val value = table.factValue(fact.id)
        when {
            value == null -> out += Failure(FACT_MALFORMED, "fact id ${fact.id} does not parse")
            !value -> out += Failure(FACT_FALSE, "fact ${fact.id} is false in the truth table")
        }
    }
}

private fun checkDiscovery(
    spec: WorldSpec,
    out: MutableList<Failure>,
) {
    val factIds = spec.facts.map { it.id }.toSet()
    for (clue in spec.clues) {
        for (fid in clue.supports) {
            if (fid !in factIds) out += Failure(UNKNOWN_REF, "clue ${clue.id} supports unknown fact $fid")
        }
    }
    for (fact in spec.facts) {
        val expected = spec.clues.filter { fact.id in it.supports }.map { it.id }.sorted()
        if (fact.discoverableVia.sorted() != expected) {
            out +=
                Failure(
                    DISCOVERY_MISMATCH,
                    "fact ${fact.id} lists clues ${fact.discoverableVia}, expected $expected",
                )
        }
    }
}

private fun checkSolvability(
    spec: WorldSpec,
    table: TruthTable,
    out: MutableList<Failure>,
) {
    val solution = solveCase(spec)
    val culprit = spec.culprit
    if (culprit !in solution.remaining) out += Failure(CULPRIT_CLEARED, "the deductive solver clears the true culprit")
    if (!solution.solved || solution.remaining != setOf(culprit)) {
        out += Failure(UNSOLVABLE, "solver reason: ${solution.reason.ifEmpty { "no unique culprit" }}")
    }
    checkPath(spec, table, out)
}

private fun checkPath(
    spec: WorldSpec,
    table: TruthTable,
    out: MutableList<Failure>,
) {
    val clueSupports = spec.clues.associate { it.id to it.supports.toSet() }
    val factIds = spec.facts.map { it.id }.toSet()
    val established = HashSet<String>()
    for (element in spec.solutionPath) {
        when {
            element in clueSupports -> established += clueSupports.getValue(element)
            element in factIds -> {
                if (element !in established) {
                    out += Failure(PATH_INVALID, "path uses $element before a clue establishes it")
                }
            }
            else -> out += Failure(PATH_INVALID, "path element $element is neither a clue nor a fact")
        }
    }
    val culprit = spec.culprit
    val crimeIds = factIds.filter { parseFactId(it)?.kind == Proposition.Kind.CRIME }.toSet()
    val crime = spec.timeline.firstOrNull { it.action.startsWith(CRIME_ACTION_PREFIX) }
    val needed = HashSet<String>(crimeIds)
    needed += motiveFactId(culprit)
    if (crime != null) {
        val crimeT = parseTime(crime.t)
        for (c in spec.characters) {
            table.presence(c.id, crimeT)?.let { room -> needed += presenceFactId(c.id, room, crimeT) }
        }
    }
    val missing = (needed - spec.solutionPath.toSet()).sorted()
    if (missing.isNotEmpty()) out += Failure(PATH_INVALID, "path omits required facts $missing")
}

private fun checkLies(
    spec: WorldSpec,
    out: MutableList<Failure>,
) {
    val characters = spec.characters.map { it.id }.toSet()
    val facts = spec.facts.associateBy { it.id }
    for (lie in spec.plannedLies) {
        if (lie.by !in characters) out += Failure(UNKNOWN_REF, "lie by unknown character ${lie.by}")
        val fact = facts[lie.about]
        when {
            fact == null -> out += Failure(UNKNOWN_REF, "lie is about unknown fact ${lie.about}")
            fact.discoverableVia.isEmpty() ->
                out += Failure(LIE_NOT_DETECTABLE, "lie about ${lie.about} has no clue to expose it")
        }
    }
}
