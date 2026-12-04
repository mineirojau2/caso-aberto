package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/solver.py: elimination over the discoverable clues only.
// It never reads the culprit field, the timeline or the truth table.

/** Outcome of [solveCase]. [path] is a replayable proof, in order. */
data class Solution(
    val solved: Boolean,
    val remaining: Set<String>,
    val path: List<String>,
    val reason: String,
)

fun solveCase(spec: WorldSpec): Solution {
    val clueByFact = LinkedHashMap<String, String>()
    for (clue in spec.clues) {
        for (fid in clue.supports) clueByFact.putIfAbsent(fid, clue.id)
    }
    val characters = spec.characters.map { it.id }.sorted()
    val established: Set<String> = clueByFact.keys

    val crimes =
        established.filter { parseFactId(it)?.kind == Proposition.Kind.CRIME }.sorted()
    if (crimes.isEmpty()) return Solution(false, characters.toSet(), emptyList(), "no_crime")

    val crimeProp = checkNotNull(parseFactId(crimes[0]))
    val sceneRoom = checkNotNull(crimeProp.room)
    val crimeT = checkNotNull(crimeProp.minutes)

    val placed = HashMap<String, String>()
    val cleared = HashSet<String>()
    for (fid in established.sorted()) {
        val prop = parseFactId(fid) ?: continue
        if (prop.kind != Proposition.Kind.PRESENCE || prop.minutes != crimeT) continue
        val who = checkNotNull(prop.who)
        val room = checkNotNull(prop.room)
        if (room == sceneRoom) placed[who] = fid else cleared += who
    }

    val path = ArrayList<String>()
    path += clueByFact.getValue(crimes[0])
    path += crimes[0]
    for (cid in characters) {
        if (cid in placed || cid in cleared) {
            val fid = placed[cid] ?: findPresence(established, cid, crimeT)
            path += clueByFact.getValue(fid)
            path += fid
        }
    }

    val remaining = characters.filter { it !in cleared }.toSet()
    if (remaining.size != 1) return Solution(false, remaining, path, "ambiguous")
    val suspect = remaining.single()
    if (suspect !in placed) return Solution(false, remaining, path, "not_placed")
    val motive = motiveFactId(suspect)
    if (motive !in established) return Solution(false, remaining, path, "no_motive")
    path += clueByFact.getValue(motive)
    path += motive
    return Solution(true, remaining, path, "")
}

private fun findPresence(
    established: Set<String>,
    who: String,
    minutes: Int,
): String {
    for (fid in established.sorted()) {
        val prop = parseFactId(fid) ?: continue
        if (prop.kind == Proposition.Kind.PRESENCE && prop.who == who && prop.minutes == minutes) return fid
    }
    throw NoSuchElementException("no presence fact for $who at $minutes")
}
