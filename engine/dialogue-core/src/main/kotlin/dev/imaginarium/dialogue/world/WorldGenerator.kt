package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/generator.py. The order of every random draw below follows
// the Python file line by line: the same seed must give the same case in both languages.

private const val REMOVE_MOTIVE_PROBABILITY = 0.4
private const val HAS_SECRET_PROBABILITY = 0.7
private const val MIN_ALIBI_OFFSET = 10
private const val MAX_ALIBI_OFFSET = 36
private const val MIN_NOISE_EVENTS = 0
private const val MAX_NOISE_EVENTS = 2
private const val LAST_FREE_GAP = 10
private const val ROOMS_MIN = 4
private const val ROOMS_MAX = 6
private const val FIRST_SCENE_ROOM_INDEX = 1

/** Symbolic case generator. Same seed, same case. The output is checked by [verifyCase]. */
fun generateCase(seed: Int): WorldSpec {
    val rng = PyRandom(seed.toLong())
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

    val characters = ArrayList<WorldCharacter>()
    for ((cid, role) in ids.zip(roles)) {
        // Short-circuit on purpose: the culprit does not draw a probability, as in Python.
        val hasMotive = cid == culprit || rng.random() < REMOVE_MOTIVE_PROBABILITY
        val secret = if (rng.random() < HAS_SECRET_PROBABILITY) rng.choice(SECRETS) else null
        val motive = if (hasMotive) rng.choice(MOTIVES) else null
        characters += WorldCharacter(id = cid, role = role, secret = secret, motive = motive)
    }

    val timeline = ArrayList<WorldEvent>()
    val noise = ArrayList<Triple<String, String, Int>>()
    for (cid in ids) {
        val anchor: Triple<Int, String, String> =
            if (cid == culprit) {
                Triple(crimeT, crimeRoom, CRIME_ACTION_PREFIX + template.crimeAction)
            } else {
                val alibiRoom = rng.choice(rooms.drop(FIRST_SCENE_ROOM_INDEX))
                val offset = rng.randrange(MIN_ALIBI_OFFSET, MAX_ALIBI_OFFSET, TIME_STEP_MINUTES)
                Triple(crimeT - offset, alibiRoom, ALIBI_ACTION)
            }
        val lastFree = anchor.first - LAST_FREE_GAP
        val slots = (DAY_START_MINUTES..lastFree step TIME_STEP_MINUTES).toList()
        val noiseCount = rng.randint(MIN_NOISE_EVENTS, MAX_NOISE_EVENTS)
        for (t in rng.sample(slots, noiseCount).sorted()) {
            val room = rng.choice(rooms)
            noise += Triple(cid, room, t)
            timeline +=
                WorldEvent(
                    t = formatTime(t),
                    who = cid,
                    where = room,
                    action = rng.choice(NOISE_ACTIONS),
                )
        }
        timeline +=
            WorldEvent(
                t = formatTime(anchor.first),
                who = cid,
                where = anchor.second,
                action = anchor.third,
            )
    }

    val place = rng.choice(PLACES)
    val era = rng.choice(ERAS)
    val base =
        WorldSpec(
            schemaVersion = SCHEMA_VERSION,
            seed = seed,
            template = template.name,
            setting = WorldSetting(place = place, era = era, rooms = rooms),
            victimOrTarget =
                WorldTarget(type = template.targetType, name = template.targetName, owner = template.owner),
            culprit = culprit,
            characters = characters,
            timeline = timeline,
            facts = emptyList(),
            plannedLies = emptyList(),
            clues = emptyList(),
            solutionPath = listOf("placeholder"),
        )
    val truth = TruthTable(base.timeline, base.characters)

    // Facts: the crime, where each character was at the crime time, each motive, and the noise
    // events that false clues will point at.
    val facts = ArrayList<WorldFact>()
    facts +=
        WorldFact(
            id = crimeFactId(crimeRoom, crimeT),
            statement = "o crime aconteceu em $crimeRoom às ${formatTime(crimeT)}",
            knownBy = listOf(culprit),
            discoverableVia = emptyList(),
        )
    val atFact = HashMap<String, String>()
    for (cid in ids) {
        val atRoom = truth.presence(cid, crimeT) ?: "None"
        val fid = presenceFactId(cid, atRoom, crimeT)
        atFact[cid] = fid
        facts +=
            WorldFact(
                id = fid,
                statement = "$cid estava em $atRoom às ${formatTime(crimeT)}",
                knownBy = listOf(cid),
                discoverableVia = emptyList(),
            )
    }
    for (c in characters) {
        val motive = c.motive ?: continue
        facts +=
            WorldFact(
                id = motiveFactId(c.id),
                statement = "${c.id} tinha motivo: $motive",
                knownBy = listOf(c.id),
                discoverableVia = emptyList(),
            )
    }
    val pickedNoise = rng.sample(noise, minOf(difficulty.falseClues, noise.size))
    val noiseFacts = ArrayList<String>()
    for ((who, room, t) in pickedNoise) {
        val fid = presenceFactId(who, room, t)
        noiseFacts += fid
        facts +=
            WorldFact(
                id = fid,
                statement = "$who estava em $room às ${formatTime(t)}",
                knownBy = listOf(who),
                discoverableVia = emptyList(),
            )
    }

    // Clues: physical evidence placed in rooms. Each supports one fact.
    val clues = ArrayList<WorldClue>()
    clues += WorldClue(id = "clue:scene", where = crimeRoom, supports = listOf(facts[0].id))
    clues += WorldClue(id = "clue:trace", where = crimeRoom, supports = listOf(atFact.getValue(culprit)))
    for (cid in ids) {
        if (cid == culprit) continue
        clues +=
            WorldClue(
                id = "clue:alibi:$cid",
                where = truth.presence(cid, crimeT) ?: crimeRoom,
                supports = listOf(atFact.getValue(cid)),
            )
    }
    for (c in characters) {
        if (c.motive == null) continue
        clues +=
            WorldClue(
                id = "clue:motive:${c.id}",
                where = rng.choice(rooms),
                supports = listOf(motiveFactId(c.id)),
            )
    }
    for ((index, fid) in noiseFacts.withIndex()) {
        clues += WorldClue(id = "clue:false:${index + 1}", where = rng.choice(rooms), supports = listOf(fid))
    }

    val discoverable =
        facts.map { fact ->
            fact.copy(discoverableVia = clues.filter { fact.id in it.supports }.map { it.id }.sorted())
        }

    // Planned lies: the culprit hides being at the scene; some innocents hide where they were.
    val lies = ArrayList<WorldLie>()
    lies += WorldLie(by = culprit, about = atFact.getValue(culprit), reason = "esconder a presença na cena")
    val innocents = ids.filter { it != culprit }
    for (cid in rng.sample(innocents, minOf(difficulty.extraLies, innocents.size))) {
        lies += WorldLie(by = cid, about = atFact.getValue(cid), reason = "esconder onde estava")
    }

    val withContent =
        base.copy(
            facts = discoverable,
            plannedLies = lies,
            clues = clues,
        )
    return withContent.copy(solutionPath = solveCase(withContent).path)
}
