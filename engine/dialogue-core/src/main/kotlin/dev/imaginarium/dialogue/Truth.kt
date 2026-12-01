package dev.imaginarium.dialogue

/** Minutes since midnight for "HH:MM". Mirrors world/truth.py. */
fun parseTime(text: String): Int {
    val match = Regex("^(\\d{2}):(\\d{2})$").find(text) ?: throw IllegalArgumentException("bad time: $text")
    return match.groupValues[1].toInt() * 60 + match.groupValues[2].toInt()
}

fun formatTime(minutes: Int): String = "%02d:%02d".format(minutes / 60, minutes % 60)

/** Room where [who] is at [minutes], or null before the first event. */
fun presence(spec: CaseSpec, who: String, minutes: Int): String? {
    var room: String? = null
    val events = spec.timeline.filter { it.who == who }.sortedBy { parseTime(it.t) }
    for (event in events) {
        if (parseTime(event.t) <= minutes) room = event.where
    }
    return room
}

/** Minutes of the crime event in the timeline. */
fun crimeMinutes(spec: CaseSpec): Int {
    val event = spec.timeline.firstOrNull { it.action.startsWith(CRIME_ACTION_PREFIX) }
        ?: throw IllegalArgumentException("case has no crime event")
    return parseTime(event.t)
}

const val CRIME_ACTION_PREFIX = "crime: "

fun presenceFactId(who: String, room: String, minutes: Int): String = "at:$who:$room@${formatTime(minutes)}"
