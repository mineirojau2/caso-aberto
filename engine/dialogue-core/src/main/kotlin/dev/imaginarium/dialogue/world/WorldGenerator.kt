package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/generator.py. The order of every random draw follows the
// Python file: the same seed must give the same case in both languages. Each stage below draws in
// the same order as its Python block, so the stages must not be reordered.

private const val MOTIVE_PROBABILITY = 0.4
private const val SECRET_PROBABILITY = 0.7
private const val MIN_ALIBI_OFFSET = 10
private const val MAX_ALIBI_OFFSET = 36
private const val MIN_NOISE_EVENTS = 0
private const val MAX_NOISE_EVENTS = 2
private const val LAST_FREE_GAP = 10
private const val FIRST_SCENE_ROOM_INDEX = 1
private const val CULPRIT_LIE_REASON = "esconder a presença na cena"
private const val INNOCENT_LIE_REASON = "esconder onde estava"
private const val SCENE_PLACEHOLDER = "placeholder"

/** Noise event: a character in a room at a time, used by the false clues. */
private typealias Noise = Triple<String, String, Int>

/** The draws that set the frame of the case: template, difficulty, rooms, suspects, crime time. */
private data class Scaffold(
    val template: CaseTemplate,
    val difficulty: Difficulty,
    val crimeRoom: String,
    val rooms: List<String>,
    val ids: List<String>,
    val culprit: String,
    val roles: List<String>,
    val crimeT: Int,
)

/** Everything drawn before the facts: the timeline, the setting and the characters. */
private data class Draft(
    val scaffold: Scaffold,
    val characters: List<WorldCharacter>,
    val timeline: List<WorldEvent>,
    val noise: List<Noise>,
    val place: String,
    val era: String,
)

/** Facts, the fact id of each suspect's presence at the crime time, and the noise facts. */
private data class Facts(
    val facts: List<WorldFact>,
    val atFact: Map<String, String>,
    val noiseFacts: List<String>,
)

/** Symbolic case generator. Same seed, same case. The output is checked by [verifyCase]. */
fun generateCase(seed: Int): WorldSpec {
    val rng = PyRandom(seed.toLong())
    val scaffold = drawScaffold(rng)
    val characters = drawCharacters(rng, scaffold)
    val (timeline, noise) = drawTimeline(rng, scaffold)
    val place = rng.choice(PLACES)
    val era = rng.choice(ERAS)
    val draft = Draft(scaffold, characters, timeline, noise, place, era)
    val facts = buildFacts(rng, draft)
    val clues = buildClues(rng, draft, facts)
    val lies = buildLies(rng, draft, facts)
    val discoverable =
        facts.facts.map { fact ->
            fact.copy(discoverableVia = clues.filter { fact.id in it.supports }.map { it.id }.sorted())
        }
    val withContent = baseSpec(seed, draft).copy(facts = discoverable, plannedLies = lies, clues = clues)
    return withContent.copy(solutionPath = solveCase(withContent).path)
}

private fun drawScaffold(rng: PyRandom): Scaffold {
    val template = TEMPLATE_ORDER[rng.randrange(0, TEMPLATE_ORDER.size)]
    val difficulty =
        Difficulty(
            suspects = rng.randint(SUSPECTS_RANGE.first, SUSPECTS_RANGE.last),
            falseClues = rng.randint(FALSE_CLUES_RANGE.first, FALSE_CLUES_RANGE.last),
            extraLies = rng.randint(EXTRA_LIES_RANGE.first, EXTRA_LIES_RANGE.last),
        )
    val crimeRoom = rng.choice(template.crimeRooms)
    val otherRooms = ROOMS.filter { it != crimeRoom }
    val roomCount = rng.randint(ROOMS_RANGE.first, ROOMS_RANGE.last)
    val rooms = listOf(crimeRoom) + rng.sample(otherRooms, roomCount - 1)
    val ids = rng.sample(NAMES, difficulty.suspects)
    val culprit = rng.choice(ids)
    val roles = rng.sample(template.roles, difficulty.suspects)
    val crimeT = rng.randrange(CRIME_WINDOW_START, CRIME_WINDOW_END + 1, TIME_STEP_MINUTES)
    return Scaffold(template, difficulty, crimeRoom, rooms, ids, culprit, roles, crimeT)
}

private fun drawCharacters(
    rng: PyRandom,
    s: Scaffold,
): List<WorldCharacter> =
    s.ids.zip(s.roles).map { (cid, role) ->
        // Short-circuit on purpose: the culprit does not draw a probability, as in Python.
        val hasMotive = cid == s.culprit || rng.random() < MOTIVE_PROBABILITY
        val secret = if (rng.random() < SECRET_PROBABILITY) rng.choice(SECRETS) else null
        val motive = if (hasMotive) rng.choice(MOTIVES) else null
        WorldCharacter(id = cid, role = role, secret = secret, motive = motive)
    }

private fun drawTimeline(
    rng: PyRandom,
    s: Scaffold,
): Pair<List<WorldEvent>, List<Noise>> {
    val timeline = ArrayList<WorldEvent>()
    val noise = ArrayList<Noise>()
    for (cid in s.ids) {
        val anchor = drawAnchor(rng, s, cid)
        val lastFree = anchor.first - LAST_FREE_GAP
        val slots = (DAY_START_MINUTES..lastFree step TIME_STEP_MINUTES).toList()
        val noiseCount = rng.randint(MIN_NOISE_EVENTS, MAX_NOISE_EVENTS)
        for (t in rng.sample(slots, noiseCount).sorted()) {
            val room = rng.choice(s.rooms)
            noise += Triple(cid, room, t)
            val action = rng.choice(NOISE_ACTIONS)
            timeline += WorldEvent(t = formatTime(t), who = cid, where = room, action = action)
        }
        timeline += WorldEvent(t = formatTime(anchor.first), who = cid, where = anchor.second, action = anchor.third)
    }
    return timeline to noise
}

/** The culprit's crime event, or an alibi for everyone else, as (minutes, room, action). */
private fun drawAnchor(
    rng: PyRandom,
    s: Scaffold,
    cid: String,
): Triple<Int, String, String> {
    if (cid == s.culprit) {
        return Triple(s.crimeT, s.crimeRoom, CRIME_ACTION_PREFIX + s.template.crimeAction)
    }
    val alibiRoom = rng.choice(s.rooms.drop(FIRST_SCENE_ROOM_INDEX))
    val offset = rng.randrange(MIN_ALIBI_OFFSET, MAX_ALIBI_OFFSET, TIME_STEP_MINUTES)
    return Triple(s.crimeT - offset, alibiRoom, ALIBI_ACTION)
}

private fun baseSpec(
    seed: Int,
    draft: Draft,
): WorldSpec {
    val s = draft.scaffold
    return WorldSpec(
        schemaVersion = SCHEMA_VERSION,
        seed = seed,
        template = s.template.name,
        setting = WorldSetting(place = draft.place, era = draft.era, rooms = s.rooms),
        victimOrTarget =
            WorldTarget(type = s.template.targetType, name = s.template.targetName, owner = s.template.owner),
        culprit = s.culprit,
        characters = draft.characters,
        timeline = draft.timeline,
        facts = emptyList(),
        plannedLies = emptyList(),
        clues = emptyList(),
        solutionPath = listOf(SCENE_PLACEHOLDER),
    )
}

private fun buildFacts(
    rng: PyRandom,
    d: Draft,
): Facts {
    val s = d.scaffold
    val truth = TruthTable(d.timeline, d.characters)
    val facts = ArrayList<WorldFact>()
    facts +=
        WorldFact(
            id = crimeFactId(s.crimeRoom, s.crimeT),
            statement = "o crime aconteceu em ${s.crimeRoom} às ${formatTime(s.crimeT)}",
            knownBy = listOf(s.culprit),
            discoverableVia = emptyList(),
        )
    val atFact = HashMap<String, String>()
    for (cid in s.ids) {
        val atRoom = truth.presence(cid, s.crimeT) ?: "None"
        val fid = presenceFactId(cid, atRoom, s.crimeT)
        atFact[cid] = fid
        facts += WorldFact(fid, "$cid estava em $atRoom às ${formatTime(s.crimeT)}", listOf(cid), emptyList())
    }
    for (c in d.characters) {
        val motive = c.motive ?: continue
        facts += WorldFact(motiveFactId(c.id), "${c.id} tinha motivo: $motive", listOf(c.id), emptyList())
    }
    val picked = rng.sample(d.noise, minOf(s.difficulty.falseClues, d.noise.size))
    val noiseFacts = ArrayList<String>()
    for ((who, room, t) in picked) {
        val fid = presenceFactId(who, room, t)
        noiseFacts += fid
        facts += WorldFact(fid, "$who estava em $room às ${formatTime(t)}", listOf(who), emptyList())
    }
    return Facts(facts, atFact, noiseFacts)
}

private fun buildClues(
    rng: PyRandom,
    d: Draft,
    f: Facts,
): List<WorldClue> {
    val s = d.scaffold
    val truth = TruthTable(d.timeline, d.characters)
    val clues = ArrayList<WorldClue>()
    clues += WorldClue(id = "clue:scene", where = s.crimeRoom, supports = listOf(f.facts[0].id))
    clues += WorldClue(id = "clue:trace", where = s.crimeRoom, supports = listOf(f.atFact.getValue(s.culprit)))
    for (cid in s.ids) {
        if (cid == s.culprit) continue
        val where = truth.presence(cid, s.crimeT) ?: s.crimeRoom
        clues += WorldClue(id = "clue:alibi:$cid", where = where, supports = listOf(f.atFact.getValue(cid)))
    }
    for (c in d.characters) {
        if (c.motive == null) continue
        clues +=
            WorldClue(id = "clue:motive:${c.id}", where = rng.choice(s.rooms), supports = listOf(motiveFactId(c.id)))
    }
    for ((index, fid) in f.noiseFacts.withIndex()) {
        clues += WorldClue(id = "clue:false:${index + 1}", where = rng.choice(s.rooms), supports = listOf(fid))
    }
    return clues
}

/** The culprit hides being at the scene; some innocents hide where they were. */
private fun buildLies(
    rng: PyRandom,
    d: Draft,
    f: Facts,
): List<WorldLie> {
    val s = d.scaffold
    val lies = arrayListOf(WorldLie(by = s.culprit, about = f.atFact.getValue(s.culprit), reason = CULPRIT_LIE_REASON))
    val innocents = s.ids.filter { it != s.culprit }
    for (cid in rng.sample(innocents, minOf(s.difficulty.extraLies, innocents.size))) {
        lies += WorldLie(by = cid, about = f.atFact.getValue(cid), reason = INNOCENT_LIE_REASON)
    }
    return lies
}
