package dev.imaginarium.spike.vad

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.FloatBuffer
import java.nio.LongBuffer

/**
 * Silero VAD v5 through ONNX Runtime. Inputs: `input` [1, 576] float (64 samples of context from the
 * previous frame followed by the 512 new samples), `state` [2, 1, 128] float, `sr` scalar int64.
 * Outputs: `output` [1, 1] probability, `stateN` [2, 1, 128] float.
 * The model is MIT licensed (see docs/third_party.md).
 */
class SileroVad(
    modelBytes: ByteArray,
) : AutoCloseable {
    private val env: OrtEnvironment = OrtEnvironment.getEnvironment()
    private val session: OrtSession = env.createSession(modelBytes, OrtSession.SessionOptions())
    private val state = FloatArray(STATE_SIZE)
    private val window = FloatArray(WINDOW_SIZE)

    /** Returns the speech probability of one frame of [FRAME_SIZE] samples in [-1, 1]. */
    fun probability(frame: FloatArray): Double {
        require(frame.size == FRAME_SIZE) { "frame must have $FRAME_SIZE samples" }
        System.arraycopy(frame, 0, window, CONTEXT_SIZE, FRAME_SIZE)
        val input = OnnxTensor.createTensor(env, FloatBuffer.wrap(window), longArrayOf(1, WINDOW_SIZE.toLong()))
        val stateTensor = OnnxTensor.createTensor(env, FloatBuffer.wrap(state), longArrayOf(STATE_LAYERS, 1, STATE_DIM))
        val sr = OnnxTensor.createTensor(env, LongBuffer.wrap(longArrayOf(SAMPLE_RATE)), longArrayOf())
        val inputs = mapOf("input" to input, "state" to stateTensor, "sr" to sr)
        val prob =
            session
                .run(inputs)
                .use { result ->
                    val probability = (result.get(0) as OnnxTensor).floatBuffer.get(0)
                    val next = (result.get(1) as OnnxTensor).floatBuffer
                    next.rewind()
                    next.get(state)
                    probability.toDouble()
                }
        input.close()
        stateTensor.close()
        sr.close()
        // The last CONTEXT_SIZE samples of this window are the context for the next frame.
        System.arraycopy(window, WINDOW_SIZE - CONTEXT_SIZE, window, 0, CONTEXT_SIZE)
        return prob
    }

    /** Clears the recurrent state and the context, for a new session. */
    fun reset() {
        state.fill(0f)
        window.fill(0f)
    }

    override fun close() {
        session.close()
    }

    companion object {
        const val FRAME_SIZE = 512
        const val SAMPLE_RATE = 16000L
        private const val CONTEXT_SIZE = 64
        private const val WINDOW_SIZE = CONTEXT_SIZE + FRAME_SIZE
        private const val STATE_LAYERS = 2L
        private const val STATE_DIM = 128L
        private const val STATE_SIZE = 2 * 128
    }
}
