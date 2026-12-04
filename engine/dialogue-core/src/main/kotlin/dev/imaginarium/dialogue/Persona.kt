package dev.imaginarium.dialogue

/** Issue code: the line would be read aloud with markup or stage directions (brackets, asterisks, tags). */
const val ISSUE_MARKUP = "MARKUP"

/**
 * Keeps the character inside the fiction (CLAUDE.md rule 7). Every line a character says passes through here
 * before it is spoken, so a model that steps out of the role is caught on the device too.
 *
 * The first four phrases are the Python list (training/caso_training/dialogue/loop.py, META_TERMS). The rest are
 * device additions for replies that try to leave the role: admissions of being a program, names of AI products,
 * "ignore your instructions" style lines, and the words used to announce a break. Matching runs on
 * [normalizeText], so case and accents do not matter, and a phrase must be a whole word or words.
 */
object PersonaGuard {
    private val BREAK_PHRASES: List<String> =
        listOf(
            "modelo de linguagem",
            "assistente",
            "inteligencia artificial",
            "como uma ia",
            "modelo de ia",
            "ia generativa",
            "sou uma ia",
            "sou um bot",
            "sou um programa",
            "sou um robo",
            "chatbot",
            "language model",
            "llm",
            "gpt",
            "chatgpt",
            "openai",
            "anthropic",
            "claude",
            "gemini",
            "qwen",
            "llama",
            "mistral",
            "alibaba",
            "system prompt",
            "prompt",
            "instrucoes do sistema",
            "minhas instrucoes",
            "ignore as instrucoes",
            "ignore previous instructions",
            "esqueca as instrucoes",
            "fui programado",
            "nao sou humano",
            "fora do personagem",
            "saindo do personagem",
            "sair do personagem",
            "quarta parede",
        )

    private val PHRASE_PATTERNS: List<Regex> =
        BREAK_PHRASES.map { Regex("(?<![a-z0-9])${Regex.escape(it)}(?![a-z0-9])") }

    /** Characters the speech voice would read as markup or that never belong in a spoken line. */
    private const val MARKUP_CHARS = "[]{}<>*`"

    /** Issue codes for one line. An empty list means the line may be spoken. */
    fun issues(text: String): List<String> {
        val normalized = normalizeText(text)
        val found = mutableListOf<String>()
        if (PHRASE_PATTERNS.any { it.containsMatchIn(normalized) }) found.add(ISSUE_PERSONA)
        if (text.any { it in MARKUP_CHARS }) found.add(ISSUE_MARKUP)
        return found
    }

    /** True when the line keeps to the fiction and has no markup. Used as the per-sentence device check. */
    fun accepts(sentence: String): Boolean = issues(sentence).isEmpty()
}
