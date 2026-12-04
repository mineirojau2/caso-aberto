package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/solver.py: elimination over the discoverable clues only.
// It never reads the culprit field, the timeline or the truth table.

private const val NO_CRIME = "no_crime"
private const val AMBIGUOUS = "ambiguous"
private const val NOT_PLACED = "not_placed"
private const val NO_MOTIVE = "no_motive"

/** Facts placed at the scene at the crime time, and characters cleared by an alibi. */
private data class Scene(
    val crime: String,
    val sceneRoom: String,
    val crimeT: Int,
    val placed: Map<String, String>,
    val cleared: Set<String>,
)

fun solveCase(spec: WorldSpec): Solution {
    val clueByFact = clueByFact(spec)
    val characters = spec.characters.map { it.id }.sorted()
    val crime = clueByFact.keys.filter { parseFactId(it)?.kind == Proposition.Kind.CRIME }.minOrNull()
    return if (crime == null) {
        Solution(false, characters.toSet(), emptyList(), NO_CRIME)
    } else {
        eliminate(clueByFact, characters, crime)
    }
}

/** First clue that supports each fact. Every clue is reachable. */
private fun clueByFact(spec: WorldSpec): Map<String, String> {
    val map = LinkedHashMap<String, String>()
    for (clue in spec.clues) {
        for (fid in clue.supports) {
            map.putIfAbsent(fid, clue.id)
        }
    }
    return map
}

private fun eliminate(
    clueByFact: Map<String, String>,
    characters: List<String>,
    crime: String,
): Solution {
    val established = clueByFact.keys
    val crimeProp = checkNotNull(parseFactId(crime))
    val scene = sceneOf(crime, crimeProp, established)
    val path = proofPath(scene, clueByFact, characters)
    val remaining = characters.filter { it !in scene.cleared }.toSet()
    val failure = failureReason(remaining, scene.placed.keys, established)
    return if (failure.isEmpty()) {
        val motive = motiveFactId(remaining.single())
        Solution(true, remaining, path + listOf(clueByFact.getValue(motive), motive), "")
    } else {
        Solution(false, remaining, path, failure)
    }
}

private fun sceneOf(
    crime: String,
    crimeProp: Proposition,
    established: Set<String>,
): Scene {
    val sceneRoom = checkNotNull(crimeProp.room)
    val crimeT = checkNotNull(crimeProp.minutes)
    val placed = HashMap<String, String>()
    val cleared = HashSet<String>()
    val presences =
        established.sorted().mapNotNull { fid ->
            parseFactId(fid)?.takeIf { it.kind == Proposition.Kind.PRESENCE && it.minutes == crimeT }?.let { fid to it }
        }
    for ((fid, prop) in presences) {
        val who = checkNotNull(prop.who)
        if (checkNotNull(prop.room) == sceneRoom) placed[who] = fid else cleared += who
    }
    return Scene(crime, sceneRoom, crimeT, placed, cleared)
}

private fun proofPath(
    scene: Scene,
    clueByFact: Map<String, String>,
    characters: List<String>,
): List<String> {
    val path = ArrayList<String>()
    path += clueByFact.getValue(scene.crime)
    path += scene.crime
    for (cid in characters) {
        if (cid in scene.placed || cid in scene.cleared) {
            val fid = scene.placed[cid] ?: findPresence(clueByFact.keys, cid, scene.crimeT)
            path += clueByFact.getValue(fid)
            path += fid
        }
    }
    return path
}

/** Empty when the elimination convicts a single character; otherwise the reason it stops. */
private fun failureReason(
    remaining: Set<String>,
    placed: Set<String>,
    established: Set<String>,
): String {
    val suspect = remaining.singleOrNull()
    return when {
        suspect == null -> AMBIGUOUS
        suspect !in placed -> NOT_PLACED
        motiveFactId(suspect) !in established -> NO_MOTIVE
        else -> ""
    }
}

private fun findPresence(
    established: Set<String>,
    who: String,
    minutes: Int,
): String =
    established.sorted().first { fid ->
        val prop = parseFactId(fid)
        prop?.kind == Proposition.Kind.PRESENCE && prop.who == who && prop.minutes == minutes
    }
