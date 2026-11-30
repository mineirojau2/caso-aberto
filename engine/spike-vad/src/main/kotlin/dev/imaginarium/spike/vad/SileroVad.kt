package dev.imaginarium.spike.vad

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.FloatBuffer
import java.nio.LongBuffer

/**
 * Silero VAD v5 through ONNX Runtime. Inputs: `input` [1, 512] float, `state` [2, 1, 128] float,
 * `sr` scalar int64. Outputs: `output` [1, 1] probability, `stateN` [2, 1, 128] float.
 * The model is MIT licensed (see docs/third_party.md).
 */
class SileroVad(
    modelBytes: ByteArray,
) : AutoCloseable {
    private val env: OrtEnvironment = OrtEnvironment.getEnvironment()
    private val session: OrtSession = env.createSession(modelBytes, OrtSession.SessionOptions())
    private val state = FloatArray(STATE_SIZE)

    /** Returns the speech probability of one frame of [FRAME_SIZE] samples in [-1, 1]. */
    fun probability(frame: FloatArray): Double {
        require(frame.size == FRAME_SIZE) { "frame must have $FRAME_SIZE samples" }
        val input = OnnxTensor.createTensor(env, FloatBuffer.wrap(frame), longArrayOf(1, FRAME_SIZE.toLong()))
        val stateTensor = OnnxTensor.createTensor(env, FloatBuffer.wrap(state), longArrayOf(STATE_LAYERS, 1, STATE_DIM))
        val sr = OnnxTensor.createTensor(env, LongBuffer.wrap(longArrayOf(SAMPLE_RATE)), longArrayOf())
        val inputs = mapOf("input" to input, "state" to stateTensor, "sr" to sr)
        return session
            .run(inputs)
            .use { result ->
                val prob = (result.get(0) as OnnxTensor).floatBuffer.get(0)
                val next = (result.get(1) as OnnxTensor).floatBuffer
                next.rewind()
                next.get(state)
                prob.toDouble()
            }.also {
                input.close()
                stateTensor.close()
                sr.close()
            }
    }

    /** Clears the recurrent state, for a new session. */
    fun reset() {
        state.fill(0f)
    }

    override fun close() {
        session.close()
    }

    companion object {
        const val FRAME_SIZE = 512
        const val SAMPLE_RATE = 16000L
        private const val STATE_LAYERS = 2L
        private const val STATE_DIM = 128L
        private const val STATE_SIZE = 2 * 128
    }
}
