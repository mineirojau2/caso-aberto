package dev.imaginarium.mind.learner

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.ln
import kotlin.math.pow
import kotlin.math.sqrt
import kotlin.random.Random

private const val MAX_PERCENT = 100

/**
 * Settings of the on-device learner. Off by default: with `enabled = false` the learner never
 * changes its weights, so the shipped behaviour is the same as before Phase 6 on the phone.
 */
data class LearnerConfig(
    val enabled: Boolean = false,
    val learningRate: Double = 0.01,
    val entropyBeta: Double = 0.01,
    val intensitySigma: Double = 0.15,
    val targetWinRate: Double = 0.5,
    val calibrationWeight: Double = 2.0,
    val earlyPenalty: Double = 1.0,
    val impossiblePenalty: Double = 2.0,
    /** Smoothing of the running win rate and of the reward baseline (exponential averages). */
    val winRateAlpha: Double = 0.1,
    val baselineAlpha: Double = 0.1,
    /** Limits per session (see [MindLearner.newSession]). */
    val maxUpdatesPerSession: Int = 200,
    val maxUpdateMillisPerSession: Long = 2_000,
    /** Updates run only while charging, idle, and with at least this battery level. */
    val minBatteryPercent: Int = 30,
) {
    init {
        require(learningRate > 0.0) { "learningRate must be positive" }
        require(winRateAlpha in 0.0..1.0 && baselineAlpha in 0.0..1.0) { "alpha must be in [0, 1]" }
        require(maxUpdatesPerSession >= 0 && maxUpdateMillisPerSession >= 0) { "limits must be >= 0" }
        require(minBatteryPercent in 0..MAX_PERCENT) { "minBatteryPercent must be in [0, 100]" }
    }
}

/** Device state the platform reports. The Android app implements it; tests use a fake. */
interface DeviceConditions {
    fun isCharging(): Boolean

    fun isIdle(): Boolean

    fun batteryPercent(): Int
}

/** Monotonic clock in milliseconds, injected so the time budget can be tested. */
fun interface Clock {
    fun nowMillis(): Long
}

/** One culprit answer during a game: the policy input and what it sampled. */
class EpisodeStep(val features: DoubleArray, val sample: PolicySample)

/** What happened in one finished game, from the policy's side (it controls the culprit). */
data class EpisodeOutcome(
    val steps: List<EpisodeStep>,
    val detectiveWon: Boolean,
    val caughtEarly: Boolean,
    val caseImpossible: Boolean,
)

sealed interface LearnResult {
    data class Updated(val reward: Double, val advantage: Double) : LearnResult

    data class Skipped(val reason: SkipReason) : LearnResult
}

enum class SkipReason { DISABLED, NOT_CHARGING_OR_IDLE, LOW_BATTERY, UPDATE_LIMIT, TIME_LIMIT }

/**
 * On-device REINFORCE with Adam, the same update as `caso_training.mind.rl` but for one game at a
 * time: after each finished game the policy takes one small step. The reward is the one of
 * `rl.episode_reward`; the group win rate and the baseline are running averages over the games
 * played on this device, because a phone has one player, not a batch.
 *
 * The learner keeps the shipped weights ([shipped]) so [reset] can return to them. Adam moments
 * are not persisted: after a restart the optimizer starts fresh, which is documented in ADR 0015.
 */
class MindLearner(
    private val shipped: PolicyNet,
    private val config: LearnerConfig,
    private val conditions: DeviceConditions,
    private val clock: Clock,
    initial: PolicyNet = shipped.copy(),
) {
    private var current: PolicyNet = initial.copy()
    private val n = current.params.size
    private val adamM = DoubleArray(n)
    private val adamV = DoubleArray(n)
    private var adamT = 0

    private var winRate = config.targetWinRate
    private var baseline: Double? = null
    private var updatesThisSession = 0
    private var millisThisSession = 0L

    /** The network the game samples from. Read-only view of the learned weights. */
    fun policy(): PolicyNet = current

    /** Starts a new session: the update and time budgets count from here. Weights are kept. */
    fun newSession() {
        updatesThisSession = 0
        millisThisSession = 0L
    }

    /** Back to the shipped weights and to a fresh optimizer. */
    fun reset() {
        current = shipped.copy()
        adamM.fill(0.0)
        adamV.fill(0.0)
        adamT = 0
        winRate = config.targetWinRate
        baseline = null
        newSession()
    }

    /** Samples one culprit answer from the current weights. */
    fun respond(
        features: DoubleArray,
        rng: Random,
    ): PolicySample {
        val d = current.distributions(features)
        val act = categorical(d.pAct, rng)
        val emo = categorical(d.pEmo, rng)
        val raw = d.mu + config.intensitySigma * gaussian(rng)
        return PolicySample(act, emo, raw, config.intensitySigma)
    }

    /** Learns from one finished game if the config and the device allow it. */
    fun learn(outcome: EpisodeOutcome): LearnResult {
        val blocked = gate()
        if (blocked != null) return LearnResult.Skipped(blocked)

        val started = clock.nowMillis()
        val win = if (outcome.detectiveWon) 1.0 else 0.0
        winRate += config.winRateAlpha * (win - winRate)
        val reward = episodeReward(outcome, winRate)
        val base = baseline ?: reward
        val advantage = reward - base
        baseline = base + config.baselineAlpha * (reward - base)

        val grad = DoubleArray(n)
        for (step in outcome.steps) {
            val g = current.gradient(step.features, step.sample, advantage, config.entropyBeta)
            for (i in 0 until n) grad[i] += g[i]
        }
        adamStep(grad)

        val elapsed = (clock.nowMillis() - started).coerceAtLeast(0L)
        updatesThisSession += 1
        millisThisSession += elapsed
        return LearnResult.Updated(reward, advantage)
    }

    /** The reason updates are blocked right now, or null when one may run. */
    private fun gate(): SkipReason? =
        when {
            !config.enabled -> SkipReason.DISABLED
            !conditions.isCharging() || !conditions.isIdle() -> SkipReason.NOT_CHARGING_OR_IDLE
            conditions.batteryPercent() < config.minBatteryPercent -> SkipReason.LOW_BATTERY
            updatesThisSession >= config.maxUpdatesPerSession -> SkipReason.UPDATE_LIMIT
            millisThisSession >= config.maxUpdateMillisPerSession -> SkipReason.TIME_LIMIT
            else -> null
        }

    /** The current weights in the exported JSON schema, for the app to store on the device. */
    fun exportJson(): String = current.toJson()

    /** Reward of one game, as in `rl.episode_reward`, with the running win rate as the group rate. */
    internal fun episodeReward(
        outcome: EpisodeOutcome,
        groupWinRate: Double,
    ): Double {
        val win = if (outcome.detectiveWon) 1.0 else 0.0
        val direction = if (groupWinRate > config.targetWinRate) 1.0 else -1.0
        val calibration =
            -config.calibrationWeight * direction * (win - config.targetWinRate)
        return -config.earlyPenalty * (if (outcome.caughtEarly) 1.0 else 0.0) -
            config.impossiblePenalty * (if (outcome.caseImpossible) 1.0 else 0.0) +
            calibration
    }

    /** Gradient ascent with Adam, the same update as `policy.Adam.step`. */
    private fun adamStep(grad: DoubleArray) {
        adamT += 1
        val b1 = ADAM_B1
        val b2 = ADAM_B2
        val p = current.params
        for (i in 0 until n) {
            adamM[i] = b1 * adamM[i] + (1 - b1) * grad[i]
            adamV[i] = b2 * adamV[i] + (1 - b2) * grad[i] * grad[i]
            val mHat = adamM[i] / (1 - b1.pow(adamT))
            val vHat = adamV[i] / (1 - b2.pow(adamT))
            p[i] = p[i] + config.learningRate * mHat / (sqrt(vHat) + ADAM_EPS)
        }
    }

    private companion object {
        const val ADAM_B1 = 0.9
        const val ADAM_B2 = 0.999
        const val ADAM_EPS = 1e-8
    }
}

private fun categorical(
    p: DoubleArray,
    rng: Random,
): Int {
    val u = rng.nextDouble()
    var acc = 0.0
    for (k in p.indices) {
        acc += p[k]
        if (u < acc) return k
    }
    return p.lastIndex
}

private const val NEG_TWO = -2.0
private val TWO_PI = 2.0 * PI

/** Standard normal draw by Box-Muller, from the injected generator (reproducible in tests). */
private fun gaussian(rng: Random): Double {
    val u1 = 1.0 - rng.nextDouble()
    val u2 = rng.nextDouble()
    return sqrt(NEG_TWO * ln(u1)) * cos(TWO_PI * u2)
}
