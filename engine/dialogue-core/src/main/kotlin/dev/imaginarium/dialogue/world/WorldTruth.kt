package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/truth.py: the only source of facts for a generated case.
// Fact ids encode their proposition, so the verifier never parses Portuguese statements.

private val TIME_REGEX = Regex("^(\\d{2}):(\\d{2})$")
private val CRIME_REGEX = Regex("^crime:([a-z0-9_]+)@(\\d{2}:\\d{2})$")
private val AT_REGEX = Regex("^at:([a-z0-9_]+):([a-z0-9_]+)@(\\d{2}:\\d{2})$")
private val MOTIVE_REGEX = Regex("^motive:([a-z0-9_]+)$")

const val MINUTES_PER_HOUR = 60

/** Minutes since midnight for an "HH:MM" string. */
fun parseTime(text: String): Int {
    val match = TIME_REGEX.find(text) ?: throw IllegalArgumentException("bad time: $text")
    val hours = match.groupValues[1].toInt()
    val minutes = match.groupValues[2].toInt()
    require(hours <= 23 && minutes <= 59) { "bad time: $text" }
    return hours * MINUTES_PER_HOUR + minutes
}

/** "HH:MM" for minutes since midnight. */
fun formatTime(minutes: Int): String = "%02d:%02d".format(minutes / MINUTES_PER_HOUR, minutes % MINUTES_PER_HOUR)

/** What a fact id stands for. [who] is null for crimes; [room] is null for motives. */
data class Proposition(
    val kind: Kind,
    val who: String?,
    val room: String?,
    val minutes: Int?,
) {
    enum class Kind { CRIME, PRESENCE, MOTIVE }
}

/** Parsed proposition of a fact id, or null when the id is malformed. */
fun parseFactId(factId: String): Proposition? {
    CRIME_REGEX.find(factId)?.let { m ->
        return Proposition(Proposition.Kind.CRIME, null, m.groupValues[1], parseTime(m.groupValues[2]))
    }
    AT_REGEX.find(factId)?.let { m ->
        return Proposition(
            Proposition.Kind.PRESENCE,
            m.groupValues[1],
            m.groupValues[2],
            parseTime(m.groupValues[3]),
        )
    }
    MOTIVE_REGEX.find(factId)?.let { m ->
        return Proposition(Proposition.Kind.MOTIVE, m.groupValues[1], null, null)
    }
    return null
}

fun crimeFactId(
    room: String,
    minutes: Int,
): String = "crime:$room@${formatTime(minutes)}"

fun presenceFactId(
    who: String,
    room: String,
    minutes: Int,
): String = "at:$who:$room@${formatTime(minutes)}"

fun motiveFactId(who: String): String = "motive:$who"

/** Evaluates propositions against a spec's timeline and characters. */
class TruthTable(
    timeline: List<WorldEvent>,
    characters: List<WorldCharacter>,
) {
    private data class Entry(val minutes: Int, val where: String, val action: String) : Comparable<Entry> {
        override fun compareTo(other: Entry): Int =
            compareValuesBy(this, other, { it.minutes }, { it.where }, { it.action })
    }

    private val events: Map<String, List<Entry>> =
        timeline
            .groupBy({ it.who }, { Entry(parseTime(it.t), it.where, it.action) })
            .mapValues { (_, entries) -> entries.sorted() }

    private val motive: Map<String, Boolean> = characters.associate { it.id to (it.motive != null) }

    private val crimes: List<Triple<Int, String, String>> =
        timeline
            .filter { it.action.startsWith(CRIME_ACTION_PREFIX) }
            .map { Triple(parseTime(it.t), it.where, it.who) }

    /** Room where [who] is at [minutes], or null before their first event. */
    fun presence(
        who: String,
        minutes: Int,
    ): String? {
        var room: String? = null
        for (entry in events[who].orEmpty()) {
            if (entry.minutes <= minutes) room = entry.where
        }
        return room
    }

    fun holds(prop: Proposition): Boolean =
        when (prop.kind) {
            Proposition.Kind.CRIME -> crimes.any { (t, room, _) -> t == prop.minutes && room == prop.room }
            Proposition.Kind.PRESENCE ->
                prop.who != null && prop.minutes != null && presence(prop.who, prop.minutes) == prop.room
            Proposition.Kind.MOTIVE -> prop.who != null && motive[prop.who] == true
        }

    /** Truth value of a fact id, or null when the id is malformed. */
    fun factValue(factId: String): Boolean? = parseFactId(factId)?.let { holds(it) }
}
