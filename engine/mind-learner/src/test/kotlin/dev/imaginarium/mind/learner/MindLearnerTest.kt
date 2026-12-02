package dev.imaginarium.mind.learner

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.double
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlin.math.abs
import kotlin.random.Random
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertTrue

private const val INPUT_DIM = 14 // FEATURE_DIM in caso_training.mind.game
private const val HIDDEN = 8
private const val TOL = 1e-9

private class FakeConditions(
    var charging: Boolean = true,
    var idle: Boolean = true,
    var battery: Int = 100,
) : DeviceConditions {
    override fun isCharging() = charging

    override fun isIdle() = idle

    override fun batteryPercent() = battery
}

private class FakeClock(var now: Long = 0L, var stepMillis: Long = 0L) : Clock {
    override fun nowMillis(): Long {
        val t = now
        now += stepMillis
        return t
    }
}

private fun randomPolicy(seed: Int): PolicyNet {
    val rng = Random(seed)
    val n = PolicyNet.paramCount(INPUT_DIM, HIDDEN)
    return PolicyNet(INPUT_DIM, HIDDEN, DoubleArray(n) { (rng.nextDouble() - 0.5) * 0.6 })
}

private fun features(seed: Int): DoubleArray {
    val rng = Random(seed)
    return DoubleArray(INPUT_DIM) { rng.nextDouble() }
}

private fun fixtureText(): String =
    checkNotNull(PolicyNet::class.java.classLoader.getResource("policy_fixture.json")) {
        "policy_fixture.json missing from test resources"
    }.readText()

private fun JsonArray.doubles(): DoubleArray = DoubleArray(size) { this[it].jsonPrimitive.double }

class MindLearnerTest {
    // Parity with numpy: forward pass, objective and gradients from training/caso_training/mind.
    @Test
    fun matchesPythonFixture() {
        val root = Json.parseToJsonElement(fixtureText()).jsonObject
        val policy = PolicyNet.fromJson(root.getValue("policy").toString())
        val cases = root.getValue("cases").jsonArray
        assertTrue(cases.isNotEmpty())
        for (case in cases) {
            val c = case.jsonObject
            val x = c.getValue("x").jsonArray.doubles()
            val sample =
                PolicySample(
                    act = c.getValue("act").jsonPrimitive.content.toInt(),
                    emo = c.getValue("emo").jsonPrimitive.content.toInt(),
                    rawIntensity = c.getValue("raw_intensity").jsonPrimitive.double,
                    sigma = c.getValue("sigma").jsonPrimitive.double,
                )
            val adv = c.getValue("adv").jsonPrimitive.double
            val beta = c.getValue("beta").jsonPrimitive.double

            val d = policy.distributions(x)
            c.getValue("p_act").jsonArray.doubles().forEachIndexed { i, v -> assertClose(v, d.pAct[i]) }
            c.getValue("p_emo").jsonArray.doubles().forEachIndexed { i, v -> assertClose(v, d.pEmo[i]) }
            assertClose(c.getValue("mu").jsonPrimitive.double, d.mu)
            assertClose(
                c.getValue("objective").jsonPrimitive.double,
                policy.objective(x, sample, adv, beta),
            )
            val expected = c.getValue("grads").jsonObject
            val grad = policy.gradient(x, sample, adv, beta)
            val flat = flattenGrads(expected)
            assertEquals(flat.size, grad.size)
            for (i in grad.indices) assertClose(flat[i], grad[i])
        }
    }

    // The analytic gradient must match finite differences of the objective.
    @Test
    fun gradientMatchesFiniteDifferences() {
        val policy = randomPolicy(7)
        val x = features(3)
        val sample = PolicySample(act = 2, emo = 4, rawIntensity = 0.3, sigma = 0.15)
        val analytic = policy.gradient(x, sample, adv = 0.8, beta = 0.05)
        val h = 1e-6
        for (i in policy.params.indices step 7) {
            val saved = policy.params[i]
            policy.params[i] = saved + h
            val up = policy.objective(x, sample, 0.8, 0.05)
            policy.params[i] = saved - h
            val down = policy.objective(x, sample, 0.8, 0.05)
            policy.params[i] = saved
            val numeric = (up - down) / (2 * h)
            assertTrue(abs(numeric - analytic[i]) < 1e-5, "param $i: $numeric vs ${analytic[i]}")
        }
    }

    @Test
    fun exportRoundTripKeepsTheDistributions() {
        val policy = randomPolicy(11)
        val back = PolicyNet.fromJson(policy.toJson())
        val x = features(5)
        val a = policy.distributions(x)
        val b = back.distributions(x)
        for (i in a.pAct.indices) assertClose(a.pAct[i], b.pAct[i])
        assertClose(a.mu, b.mu)
    }

    @Test
    fun learningIsOffByDefault() {
        assertEquals(false, LearnerConfig().enabled)
        val shipped = randomPolicy(1)
        val before = shipped.params.copyOf()
        val learner = MindLearner(shipped, LearnerConfig(), FakeConditions(), FakeClock())
        val result = learner.learn(outcome(caughtEarly = true, steps = steps(learner, 4)))
        assertEquals(LearnResult.Skipped(SkipReason.DISABLED), result)
        assertTrue(before.contentEquals(learner.policy().params))
    }

    @Test
    fun updatesWaitForChargingIdleAndBattery() {
        val conditions = FakeConditions()
        val learner = enabledLearner(conditions = conditions)
        val out = outcome(caughtEarly = false, steps = steps(learner, 3))

        conditions.charging = false
        assertEquals(LearnResult.Skipped(SkipReason.NOT_CHARGING_OR_IDLE), learner.learn(out))
        conditions.charging = true
        conditions.idle = false
        assertEquals(LearnResult.Skipped(SkipReason.NOT_CHARGING_OR_IDLE), learner.learn(out))
        conditions.idle = true
        conditions.battery = 10
        assertEquals(LearnResult.Skipped(SkipReason.LOW_BATTERY), learner.learn(out))
        conditions.battery = 90
        assertIs<LearnResult.Updated>(learner.learn(out))
    }

    @Test
    fun updateCountLimitIsPerSession() {
        val config = learnerConfig(maxUpdatesPerSession = 2)
        val learner = MindLearner(randomPolicy(2), config, FakeConditions(), FakeClock())
        val out = outcome(caughtEarly = false, steps = steps(learner, 2))
        assertIs<LearnResult.Updated>(learner.learn(out))
        assertIs<LearnResult.Updated>(learner.learn(out))
        assertEquals(LearnResult.Skipped(SkipReason.UPDATE_LIMIT), learner.learn(out))
        learner.newSession()
        assertIs<LearnResult.Updated>(learner.learn(out))
    }

    @Test
    fun timeLimitStopsUpdates() {
        // Each update takes 500 ms on the fake clock; the budget is 1000 ms.
        val clock = FakeClock(stepMillis = 500L)
        val config = learnerConfig(maxUpdateMillisPerSession = 1000L, maxUpdatesPerSession = 100)
        val learner = MindLearner(randomPolicy(3), config, FakeConditions(), clock)
        val out = outcome(caughtEarly = false, steps = steps(learner, 2))
        assertIs<LearnResult.Updated>(learner.learn(out))
        assertIs<LearnResult.Updated>(learner.learn(out))
        assertEquals(LearnResult.Skipped(SkipReason.TIME_LIMIT), learner.learn(out))
    }

    @Test
    fun resetReturnsToTheShippedWeights() {
        val shipped = randomPolicy(4)
        val original = shipped.params.copyOf()
        val learner = enabledLearner(shipped)
        val out = outcome(caughtEarly = true, steps = steps(learner, 5))
        repeat(5) { learner.learn(out) }
        assertTrue(!original.contentEquals(learner.policy().params), "learning should move the weights")
        learner.reset()
        assertTrue(original.contentEquals(learner.policy().params))
        assertTrue(original.contentEquals(shipped.params))
    }

    // Sanity: episodes where the policy reveals early are penalised, so reveal should become less likely.
    @Test
    fun learnsToAvoidTheEarlyCatchAction() {
        val learner = enabledLearner(config = learnerConfig(learningRate = 0.05))
        val x = features(9)
        val probe = learner.policy().distributions(x).pAct[ACT_REVEAL]
        val rng = Random(42)
        repeat(400) {
            val step = EpisodeStep(x, learner.respond(x, rng))
            val caughtEarly = step.sample.act == ACT_REVEAL
            val outcome =
                EpisodeOutcome(
                    listOf(step),
                    detectiveWon = false,
                    caughtEarly = caughtEarly,
                    caseImpossible = false,
                )
            learner.learn(outcome)
        }
        val after = learner.policy().distributions(x).pAct[ACT_REVEAL]
        assertTrue(after < probe - 0.05, "P(reveal) went from $probe to $after")
    }

    private fun flattenGrads(obj: JsonObject): DoubleArray {
        val out = ArrayList<Double>()
        for (name in listOf("W1", "b1", "W2", "b2", "Wo", "bo")) {
            flatten(obj.getValue(name), out)
        }
        return out.toDoubleArray()
    }

    private fun flatten(
        value: kotlinx.serialization.json.JsonElement,
        out: MutableList<Double>,
    ) {
        when (value) {
            is JsonArray -> value.forEach { flatten(it, out) }
            else -> out.add(value.jsonPrimitive.double)
        }
    }

    private fun steps(
        learner: MindLearner,
        n: Int,
    ): List<EpisodeStep> {
        val rng = Random(n)
        return List(n) { i ->
            val x = features(100 + i)
            EpisodeStep(x, learner.respond(x, rng))
        }
    }

    private fun outcome(
        caughtEarly: Boolean,
        steps: List<EpisodeStep>,
    ) = EpisodeOutcome(
        steps = steps,
        detectiveWon = caughtEarly,
        caughtEarly = caughtEarly,
        caseImpossible = false,
    )

    private fun learnerConfig(
        learningRate: Double = 0.01,
        maxUpdatesPerSession: Int = 200,
        maxUpdateMillisPerSession: Long = 2_000L,
    ) = LearnerConfig(
        enabled = true,
        learningRate = learningRate,
        maxUpdatesPerSession = maxUpdatesPerSession,
        maxUpdateMillisPerSession = maxUpdateMillisPerSession,
    )

    private fun enabledLearner(
        shipped: PolicyNet = randomPolicy(5),
        config: LearnerConfig = learnerConfig(),
        conditions: FakeConditions = FakeConditions(),
    ) = MindLearner(shipped, config, conditions, FakeClock())

    private fun assertClose(
        expected: Double,
        actual: Double,
    ) {
        assertTrue(abs(expected - actual) < TOL, "expected $expected, got $actual")
    }

    private companion object {
        const val ACT_REVEAL = 0
    }
}
