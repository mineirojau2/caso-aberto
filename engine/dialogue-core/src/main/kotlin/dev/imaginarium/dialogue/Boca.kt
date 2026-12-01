package dev.imaginarium.dialogue

/** One chat message, same roles as the Python prompt. */
data class ChatMessage(val role: String, val content: String)

/** Anything that turns chat messages into a reply (the llama.cpp bridge on the phone). */
interface Mouth {
    val name: String

    fun generate(
        messages: List<ChatMessage>,
        maxNewTokens: Int,
    ): String
}

const val MAX_NEW_TOKENS = 80

private val ACT_GLOSS =
    mapOf(
        "reveal" to "responda à pergunta com a informação do conteúdo, sem rodeios",
        "deny" to "negue a acusação e diga apenas a versão do conteúdo",
        "deflect" to "desconverse, sem dar nenhum lugar nem horário",
        "omit" to "não dê a informação",
        "get_angry" to "demonstre irritação",
        "concede" to "admita o que foi dito",
    )
private val EMOTION_GLOSS =
    mapOf(
        "neutral" to "neutra",
        "nervous" to "nervosa",
        "angry" to "irritada",
        "calm" to "calma",
        "sad" to "triste",
        "amused" to "divertida",
    )

/** Port of boca.sheet_for: name from id, personality from role, no secret in the prompt. */
fun buildMessages(
    character: Character,
    act: DialogAct,
    question: Question,
    maxWords: Int,
): List<ChatMessage> {
    val name =
        character.id.replace('_', ' ').split(' ').joinToString(" ") { part ->
            part.replaceFirstChar { it.uppercase() }
        }
    val personality = listOf("${character.role} de uma pensão de 1958", "reservada", "educada")
    val speechStyle = listOf("frases curtas", "tom de conversa do dia a dia")
    val system =
        "Você é $name, ${personality[0]}. " +
            "Personalidade: ${personality.drop(1).joinToString(", ")}. " +
            "Estilo de fala: ${speechStyle.joinToString(", ")}. " +
            "Fale em português do Brasil, em uma ou duas frases, com no máximo $maxWords palavras. " +
            "Responda apenas com a fala do personagem, sem aspas, sem explicações e sem comentar " +
            "que é uma IA."
    val user =
        "Pergunta do detetive: ${questionText(question)}\n" +
            "Ato: ${ACT_GLOSS[act.act]}.\n" +
            "Conteúdo a comunicar: ${act.content}.\n" +
            "Emoção: ${EMOTION_GLOSS[act.emotion.label]}.\n" +
            "Não cite nenhum lugar ou horário além dos que estão no conteúdo."
    return listOf(ChatMessage("system", system), ChatMessage("user", user))
}

/** Qwen2.5 ChatML prompt, same layout as the tokenizer's chat template with a system message. */
fun chatMlPrompt(messages: List<ChatMessage>): String {
    val body = messages.joinToString("") { "<|im_start|>${it.role}\n${it.content}<|im_end|>\n" }
    return body + "<|im_start|>assistant\n"
}
