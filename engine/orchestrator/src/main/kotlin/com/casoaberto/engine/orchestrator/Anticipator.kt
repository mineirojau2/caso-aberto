package com.casoaberto.engine.orchestrator

import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.async

/** A response generated from partial STT, ready to be used if the final text has the same intent. */
data class Prepared(
    val act: DialogAct,
    val sentences: List<String>,
    /** How long the mind and mouth took to produce this response. */
    val generationMs: Long,
    /** Generation time that was taken off the critical path (set by [Anticipator.takeFor]). */
    val savedMs: Long = 0,
)

/**
 * Counters for anticipation. Hit rate = hits / (hits + misses), over turns that had a speculation to check.
 * savedMs = for each hit, generation time minus the time still spent waiting after the final text arrived.
 */
class AnticipationStats {
    var started = 0
    var superseded = 0
    var hits = 0
    var misses = 0
    var turnsWithoutSpeculation = 0
    var savedMs = 0L

    val hitRate: Double
        get() = if (hits + misses == 0) 0.0 else hits.toDouble() / (hits + misses)
}

/**
 * Starts generating a response from a partial STT text once its intent has been stable for
 * [onPartial]'s `stableAfter` partials. When the final text arrives, the prepared response is used
 * if the final intent matches; otherwise the speculation is cancelled and the turn is generated again.
 */
class Anticipator(
    private val mind: Mind,
    private val mouth: Mouth,
    private val scope: CoroutineScope,
    private val clock: Clock,
    private val stats: AnticipationStats,
) {
    private class Speculation(val intent: String, val job: Deferred<Prepared>)

    private val lock = Any()
    private var streakIntent: String? = null
    private var streak = 0
    private var speculation: Speculation? = null

    fun onPartial(
        text: String,
        stableAfter: Int,
    ) {
        val intent = mind.predictIntent(text)
        synchronized(lock) {
            if (intent == null) {
                streakIntent = null
                streak = 0
                return
            }
            streak = if (intent == streakIntent) streak + 1 else 1
            streakIntent = intent
            val current = speculation
            if (current != null && current.intent != intent) {
                current.job.cancel()
                speculation = null
                stats.superseded++
            }
            if (speculation == null && streak >= stableAfter) {
                speculation = Speculation(intent, startSpeculation(text))
                stats.started++
            }
        }
    }

    /**
     * Returns the prepared response when the final text matches the speculated intent, else null.
     * Always clears the speculation: a speculation belongs to one utterance.
     */
    suspend fun takeFor(finalText: String): Prepared? {
        val taken = claimSpeculation()
        val finalAt = clock.nowMs()
        return when {
            taken == null -> null
            mind.predictIntent(finalText) != taken.intent -> {
                taken.job.cancel()
                recordMiss()
                null
            }
            else -> awaitOrMiss(taken.job)?.let { credit(it, waitedMs = clock.nowMs() - finalAt) }
        }
    }

    private fun claimSpeculation(): Speculation? =
        synchronized(lock) {
            val s = speculation
            speculation = null
            streakIntent = null
            streak = 0
            if (s == null) stats.turnsWithoutSpeculation++
            s
        }

    private fun recordMiss() {
        synchronized(lock) { stats.misses++ }
    }

    /** A failed speculation must never break the real response: it counts as a miss and generation runs again. */
    @Suppress("TooGenericExceptionCaught", "SwallowedException")
    private suspend fun awaitOrMiss(job: Deferred<Prepared>): Prepared? =
        try {
            job.await()
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            recordMiss()
            null
        }

    private fun credit(
        prepared: Prepared,
        waitedMs: Long,
    ): Prepared {
        val saved = (prepared.generationMs - waitedMs).coerceAtLeast(0L)
        synchronized(lock) {
            stats.hits++
            stats.savedMs += saved
        }
        return prepared.copy(savedMs = saved)
    }

    private fun startSpeculation(text: String): Deferred<Prepared> =
        scope.async {
            val t0 = clock.nowMs()
            val act = mind.decide(text, speculative = true)
            val sentences = mouth.speak(act, text).toSentences()
            Prepared(act, sentences, generationMs = clock.nowMs() - t0)
        }
}
