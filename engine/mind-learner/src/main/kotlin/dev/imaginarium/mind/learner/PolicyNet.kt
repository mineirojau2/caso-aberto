package dev.imaginarium.mind.learner

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.double
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.tanh

/** Number of dialogue acts, emotions and outputs; same order as `caso_training.mind.game`. */
private const val HALF = 0.5

const val N_ACT = 6
const val N_EMO = 6
const val N_OUT = N_ACT + N_EMO + 1

/** Parameter names in the order they are stored in the flat array (same as `policy.PolicyNet`). */
private val PARAM_ORDER = listOf("W1", "b1", "W2", "b2", "Wo", "bo")

/**
 * Two tanh layers and a linear head, as in `training/caso_training/mind/policy.py`.
 *
 * All parameters live in one flat [DoubleArray] so the optimizer and the gradient accumulator stay
 * simple. [offsets] says where each named block starts. The weight matrices are row-major
 * `[input][output]`, the same as the numpy arrays exported by `PolicyNet.to_dict()`.
 */
class PolicyNet(val inputDim: Int, val hidden: Int, val params: DoubleArray) {
    init {
        require(params.size == paramCount(inputDim, hidden)) {
            "expected ${paramCount(inputDim, hidden)} parameters, got ${params.size}"
        }
    }

    private val offW1 = 0
    private val offB1 = offW1 + inputDim * hidden
    private val offW2 = offB1 + hidden
    private val offB2 = offW2 + hidden * hidden
    private val offWo = offB2 + hidden
    private val offBo = offWo + hidden * N_OUT

    /** Copy of the parameters, so a learner can keep the shipped weights for reset. */
    fun copy(): PolicyNet = PolicyNet(inputDim, hidden, params.copyOf())

    /** Forward pass: act probabilities, emotion probabilities and the intensity mean. */
    fun distributions(x: DoubleArray): Distributions {
        val fw = forward(x)
        return Distributions(
            pAct = softmax(fw.out.copyOfRange(0, N_ACT)),
            pEmo = softmax(fw.out.copyOfRange(N_ACT, N_ACT + N_EMO)),
            mu = sigmoid(fw.out[N_OUT - 1]),
        )
    }

    /**
     * Gradient of `adv * log pi(a|x) + beta * H(pi(.|x))` for the given sample, with respect to
     * every parameter, in the same flat layout as [params]. Mirrors `log_prob_entropy_grads`.
     */
    fun gradient(
        x: DoubleArray,
        sample: PolicySample,
        adv: Double,
        beta: Double,
    ): DoubleArray {
        val fw = forward(x)
        val dOut = outputDelta(fw.out, sample, adv, beta)
        val g = DoubleArray(params.size)
        // Output layer: Wo[j][k] has gradient h2[j] * dOut[k]; bo has dOut.
        for (j in 0 until hidden) {
            for (k in 0 until N_OUT) g[offWo + j * N_OUT + k] = fw.h2[j] * dOut[k]
        }
        for (k in 0 until N_OUT) g[offBo + k] = dOut[k]
        // Hidden layer 2.
        val dZ2 =
            DoubleArray(hidden) { j ->
                var s = 0.0
                for (k in 0 until N_OUT) s += params[offWo + j * N_OUT + k] * dOut[k]
                s * (1.0 - fw.h2[j] * fw.h2[j])
            }
        for (i in 0 until hidden) {
            for (j in 0 until hidden) g[offW2 + i * hidden + j] = fw.h1[i] * dZ2[j]
        }
        for (j in 0 until hidden) g[offB2 + j] = dZ2[j]
        // Hidden layer 1.
        val dZ1 =
            DoubleArray(hidden) { i ->
                var s = 0.0
                for (j in 0 until hidden) s += params[offW2 + i * hidden + j] * dZ2[j]
                s * (1.0 - fw.h1[i] * fw.h1[i])
            }
        for (i in 0 until inputDim) {
            for (j in 0 until hidden) g[offW1 + i * hidden + j] = x[i] * dZ1[j]
        }
        for (j in 0 until hidden) g[offB1 + j] = dZ1[j]
        return g
    }

    /** d(objective)/d(output logits and intensity logit), before the output layer. */
    private fun outputDelta(
        out: DoubleArray,
        sample: PolicySample,
        adv: Double,
        beta: Double,
    ): DoubleArray {
        val pa = softmax(out.copyOfRange(0, N_ACT))
        val pe = softmax(out.copyOfRange(N_ACT, N_ACT + N_EMO))
        val mu = sigmoid(out[N_OUT - 1])
        val entA = entropy(pa)
        val entE = entropy(pe)
        val dOut = DoubleArray(N_OUT)
        for (k in 0 until N_ACT) {
            val onehot = if (k == sample.act) 1.0 else 0.0
            dOut[k] = adv * (onehot - pa[k]) - beta * pa[k] * (ln(pa[k] + EPS) + entA)
        }
        for (k in 0 until N_EMO) {
            val onehot = if (k == sample.emo) 1.0 else 0.0
            dOut[N_ACT + k] = adv * (onehot - pe[k]) - beta * pe[k] * (ln(pe[k] + EPS) + entE)
        }
        val s2 = sample.sigma * sample.sigma
        dOut[N_OUT - 1] = adv * (sample.rawIntensity - mu) / s2 * mu * (1.0 - mu)
        return dOut
    }

    /** The scalar that [gradient] differentiates. Used by tests and to check the gradient. */
    fun objective(
        x: DoubleArray,
        sample: PolicySample,
        adv: Double,
        beta: Double,
    ): Double {
        val d = distributions(x)
        val logp = ln(d.pAct[sample.act]) + ln(d.pEmo[sample.emo])
        val z = (sample.rawIntensity - d.mu) / sample.sigma
        val logn = -HALF * z * z
        return adv * (logp + logn) + beta * (entropy(d.pAct) + entropy(d.pEmo))
    }

    /** Exports the weights in the schema of `PolicyNet.to_dict()` (schema 0.1). */
    fun toJson(): String {
        val weights =
            JsonObject(
                mapOf(
                    "W1" to matrix(offW1, inputDim, hidden),
                    "b1" to vector(offB1, hidden),
                    "W2" to matrix(offW2, hidden, hidden),
                    "b2" to vector(offB2, hidden),
                    "Wo" to matrix(offWo, hidden, N_OUT),
                    "bo" to vector(offBo, N_OUT),
                ),
            )
        return JsonObject(
            mapOf(
                "schema_version" to JsonPrimitive("0.1"),
                "kind" to JsonPrimitive("mind_policy"),
                "hidden_size" to JsonPrimitive(hidden),
                "activation" to JsonPrimitive("tanh"),
                "weights" to weights,
            ),
        ).toString()
    }

    private fun matrix(
        off: Int,
        rows: Int,
        cols: Int,
    ) = JsonArray(
        List(rows) { r -> JsonArray(List(cols) { c -> JsonPrimitive(params[off + r * cols + c]) }) },
    )

    private fun vector(
        off: Int,
        n: Int,
    ) = JsonArray(List(n) { JsonPrimitive(params[off + it]) })

    private class Forward(val h1: DoubleArray, val h2: DoubleArray, val out: DoubleArray)

    private fun forward(x: DoubleArray): Forward {
        require(x.size == inputDim) { "expected $inputDim features, got ${x.size}" }
        val h1 =
            DoubleArray(hidden) { j ->
                var s = params[offB1 + j]
                for (i in 0 until inputDim) s += x[i] * params[offW1 + i * hidden + j]
                tanh(s)
            }
        val h2 =
            DoubleArray(hidden) { j ->
                var s = params[offB2 + j]
                for (i in 0 until hidden) s += h1[i] * params[offW2 + i * hidden + j]
                tanh(s)
            }
        val out =
            DoubleArray(N_OUT) { k ->
                var s = params[offBo + k]
                for (j in 0 until hidden) s += h2[j] * params[offWo + j * N_OUT + k]
                s
            }
        return Forward(h1, h2, out)
    }

    data class Distributions(val pAct: DoubleArray, val pEmo: DoubleArray, val mu: Double)

    companion object {
        const val EPS = 1e-12

        fun paramCount(
            inputDim: Int,
            hidden: Int,
        ): Int = inputDim * hidden + hidden + hidden * hidden + hidden + hidden * N_OUT + N_OUT

        /** Parses a policy exported by `PolicyNet.to_dict()` (or `toJson`). */
        fun fromJson(text: String): PolicyNet {
            val root = Json.parseToJsonElement(text).jsonObject
            require(root["kind"]?.jsonPrimitive?.content == "mind_policy") { "not a mind_policy file" }
            val weights = root.getValue("weights").jsonObject
            val w1 = weights.matrix("W1")
            val hidden = root.getValue("hidden_size").jsonPrimitive.content.toInt()
            val inputDim = w1.size
            val flat = ArrayList<Double>(paramCount(inputDim, hidden))
            for (name in PARAM_ORDER) {
                val value = weights.getValue(name)
                flattenInto(value, flat)
            }
            return PolicyNet(inputDim, hidden, flat.toDoubleArray())
        }

        private fun JsonObject.matrix(name: String): List<List<Double>> =
            getValue(name).jsonArray.map { row -> row.jsonArray.map { it.jsonPrimitive.double } }

        private fun flattenInto(
            value: JsonElement,
            out: MutableList<Double>,
        ) {
            when (value) {
                is JsonPrimitive -> out.add(value.double)
                is JsonArray -> value.forEach { flattenInto(it, out) }
                else -> error("unexpected weight value")
            }
        }

        fun softmax(z: DoubleArray): DoubleArray {
            val m = z.max()
            val e = DoubleArray(z.size) { exp(z[it] - m) }
            val s = e.sum()
            return DoubleArray(z.size) { e[it] / s }
        }

        fun sigmoid(z: Double): Double = 1.0 / (1.0 + exp(-z))

        fun entropy(p: DoubleArray): Double = -p.sumOf { it * ln(it + EPS) }
    }
}

/** One sampled decision: the indices, the raw Gaussian draw and its sigma (needed for the gradient). */
data class PolicySample(val act: Int, val emo: Int, val rawIntensity: Double, val sigma: Double)
