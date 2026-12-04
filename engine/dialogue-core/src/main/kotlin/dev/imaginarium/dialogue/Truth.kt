package dev.imaginarium.dialogue

private const val MINUTES_PER_HOUR = 60
private val TIME_REGEX = Regex("^(\\d{2}):(\\d{2})$")

/** Minutes since midnight for "HH:MM". Mirrors world/truth.py. */
fun parseTime(text: String): Int {
    val match = TIME_REGEX.find(text) ?: throw IllegalArgumentException("bad time: $text")
    return match.groupValues[1].toInt() * MINUTES_PER_HOUR + match.groupValues[2].toInt()
}

fun formatTime(minutes: Int): String = "%02d:%02d".format(minutes / MINUTES_PER_HOUR, minutes % MINUTES_PER_HOUR)

/** Room where [who] is at [minutes], or null before the first event. */
fun presence(
    spec: CaseSpec,
    who: String,
    minutes: Int,
): String? =
    spec.timeline
        .filter { it.who == who && parseTime(it.t) <= minutes }
        .maxByOrNull { parseTime(it.t) }
        ?.where

/** Minutes of the crime event in the timeline. */
fun crimeMinutes(spec: CaseSpec): Int {
    val event =
        spec.timeline.firstOrNull { it.action.startsWith(CRIME_ACTION_PREFIX) }
            ?: throw IllegalArgumentException("case has no crime event")
    return parseTime(event.t)
}

/** Room of the crime event in the timeline. */
fun crimeRoom(spec: CaseSpec): String =
    spec.timeline.firstOrNull { it.action.startsWith(CRIME_ACTION_PREFIX) }?.where
        ?: throw IllegalArgumentException("case has no crime event")

const val CRIME_ACTION_PREFIX = "crime: "

fun presenceFactId(
    who: String,
    room: String,
    minutes: Int,
): String = "at:$who:$room@${formatTime(minutes)}"
