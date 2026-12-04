package dev.imaginarium.dialogue.world

// Port of training/caso_training/world/config.py. Values must match the Python file exactly:
// the parity test (WorldParityTest) fails on any drift.

const val SCHEMA_VERSION = "0.1"

const val MIN_TRAVEL_MINUTES = 2
const val TIME_STEP_MINUTES = 5
const val DAY_START_MINUTES = 18 * 60
const val CRIME_WINDOW_START = 19 * 60
const val CRIME_WINDOW_END = 22 * 60

/** A timeline event whose action starts with this prefix is the crime itself. */
const val CRIME_ACTION_PREFIX = "crime: "

const val ALIBI_ACTION = "fica no mesmo lugar"

private const val SUSPECTS_MIN = 3
private const val SUSPECTS_MAX = 5
private const val FALSE_CLUES_MIN = 0
private const val FALSE_CLUES_MAX = 2
private const val EXTRA_LIES_MIN = 0
private const val EXTRA_LIES_MAX = 2
private const val ROOMS_MIN = 4
private const val ROOMS_MAX = 6

/** Difficulty ranges, inclusive on both ends. */
val SUSPECTS_RANGE = SUSPECTS_MIN..SUSPECTS_MAX
val FALSE_CLUES_RANGE = FALSE_CLUES_MIN..FALSE_CLUES_MAX
val EXTRA_LIES_RANGE = EXTRA_LIES_MIN..EXTRA_LIES_MAX
val ROOMS_RANGE = ROOMS_MIN..ROOMS_MAX

/** What was taken, broken or lost, and how the culprit acts. */
data class CaseTemplate(
    val name: String,
    val targetType: String,
    val targetName: String,
    val owner: String,
    val crimeRooms: List<String>,
    val crimeAction: String,
    val roles: List<String>,
)

val THEFT =
    CaseTemplate(
        name = "theft",
        targetType = "object",
        targetName = "broche de esmeralda",
        owner = "dona_lurdes",
        crimeRooms = listOf("quarto_3", "escritorio", "sala"),
        crimeAction = "furta o broche de esmeralda",
        roles = listOf("hospede", "cozinheira", "jardineiro", "sobrinho", "motorista", "costureira"),
    )

val SABOTAGE =
    CaseTemplate(
        name = "sabotage",
        targetType = "object",
        targetName = "gerador do teatro",
        owner = "dono_teatro",
        crimeRooms = listOf("casa_de_maquinas", "palco"),
        crimeAction = "sabota o gerador do teatro",
        roles = listOf("tecnico", "atriz", "bilheteiro", "ensaiador", "contrarregra", "maquinista"),
    )

val DISAPPEARANCE =
    CaseTemplate(
        name = "disappearance",
        targetType = "person",
        targetName = "Helena",
        owner = "familia_helena",
        crimeRooms = listOf("jardim", "quarto_2"),
        crimeAction = "leva Helena para fora da casa",
        roles = listOf("vizinho", "enfermeira", "primo", "caseiro", "amiga", "padre"),
    )

/** Same order as TEMPLATE_ORDER in config.py: the first random draw indexes this list. */
val TEMPLATE_ORDER: List<CaseTemplate> = listOf(THEFT, SABOTAGE, DISAPPEARANCE)

val ROOMS: List<String> =
    listOf(
        "hall",
        "cozinha",
        "sala",
        "quarto_1",
        "quarto_2",
        "quarto_3",
        "jardim",
        "biblioteca",
        "escritorio",
        "garagem",
        "palco",
        "casa_de_maquinas",
        "varanda",
    )

val PLACES: List<String> =
    listOf("Pensão Santa Clara", "Mansão Vale Verde", "Hotel Estrela do Sul", "Teatro São Pedro")

val ERAS: List<String> = listOf("1958", "1962", "1971")

val NAMES: List<String> = listOf("ary", "celia", "tito", "rosa", "nilo", "ines", "bento", "lia")

val MOTIVES: List<String> =
    listOf("dívidas de jogo", "pagar agiota", "vingança", "herança", "ciúme", "chantagem")

val SECRETS: List<String> =
    listOf("namoro escondido", "remédio controlado", "passado na prisão", "contrabando de cigarros", "carta anônima")

val NOISE_ACTIONS: List<String> = listOf("circula pela casa", "conversa baixo", "lê um jornal", "toma chá")

/** Difficulty knobs of one case. Values outside the configured ranges are rejected. */
data class Difficulty(
    val suspects: Int,
    val falseClues: Int,
    val extraLies: Int,
) {
    init {
        require(suspects in SUSPECTS_RANGE) { "suspects=$suspects outside $SUSPECTS_RANGE" }
        require(falseClues in FALSE_CLUES_RANGE) { "falseClues=$falseClues outside $FALSE_CLUES_RANGE" }
        require(extraLies in EXTRA_LIES_RANGE) { "extraLies=$extraLies outside $EXTRA_LIES_RANGE" }
    }
}
