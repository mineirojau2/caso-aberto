package dev.imaginarium.dialogue.world

import kotlin.math.ceil
import kotlin.math.ln

// MT19937 constants (Matsumoto and Nishimura) and CPython's random module choices.
private const val STATE_SIZE = 624
private const val SHIFT_SIZE = 397
private const val WORD_BITS = 32
private const val WORD_MASK = 0xffffffffL
private const val UPPER_MASK = 0x80000000L
private const val LOWER_MASK = 0x7fffffffL
private const val MATRIX_A = 0x9908b0dfL
private const val TOP_BIT = 0x80000000L
private const val TEMPER_MASK_B = 0x9d2c5680L
private const val TEMPER_MASK_C = 0xefc60000L
private const val TEMPER_SHIFT_U = 11
private const val TEMPER_SHIFT_S = 7
private const val TEMPER_SHIFT_T = 15
private const val TEMPER_SHIFT_L = 18
private const val INIT_SEED = 19650218L
private const val INIT_MULTIPLIER = 1812433253L
private const val KEY_MULTIPLIER = 1664525L
private const val SHUFFLE_MULTIPLIER = 1566083941L
private const val PREVIOUS_SHIFT = 30
private const val MANTISSA_SHIFT_A = 5
private const val MANTISSA_SHIFT_B = 6
private const val TWO_POW_26 = 67108864.0
private const val TWO_POW_53 = 9007199254740992.0
private const val SAMPLE_SETSIZE_BASE = 21
private const val SAMPLE_SMALL_K = 5
private const val SAMPLE_POOL_FACTOR = 3.0
private const val SAMPLE_LOG_BASE = 4.0

/**
 * A bit-for-bit copy of CPython's `random.Random` for integer seeds (MT19937 with
 * `init_by_array`), with the methods the world generator uses: `random`, `randrange`,
 * `randint`, `choice` and `sample`. The Python generator and this class must draw the same
 * numbers in the same order, or the same seed gives a different case (CLAUDE.md rule 8).
 */
class PyRandom(seed: Long) {
    private val mt = LongArray(STATE_SIZE)
    private var mti = STATE_SIZE + 1

    init {
        require(seed >= 0) { "seed must not be negative: $seed" }
        initByArray(mt, wordsOf(seed))
        mti = STATE_SIZE
    }

    /** Next 32-bit output, as CPython's genrand_uint32. */
    private fun nextWord(): Long {
        if (mti >= STATE_SIZE) regenerate()
        var y = mt[mti++]
        y = y xor (y ushr TEMPER_SHIFT_U)
        y = y xor ((y shl TEMPER_SHIFT_S) and TEMPER_MASK_B)
        y = y xor ((y shl TEMPER_SHIFT_T) and TEMPER_MASK_C)
        y = y xor (y ushr TEMPER_SHIFT_L)
        return y and WORD_MASK
    }

    private fun regenerate() {
        for (kk in 0 until STATE_SIZE - SHIFT_SIZE) {
            mt[kk] = mt[kk + SHIFT_SIZE] xor twist(mt[kk], mt[kk + 1])
        }
        for (kk in STATE_SIZE - SHIFT_SIZE until STATE_SIZE - 1) {
            mt[kk] = mt[kk + (SHIFT_SIZE - STATE_SIZE)] xor twist(mt[kk], mt[kk + 1])
        }
        mt[STATE_SIZE - 1] = mt[SHIFT_SIZE - 1] xor twist(mt[STATE_SIZE - 1], mt[0])
        mti = 0
    }

    /** Uniform float in [0, 1), as CPython's `random()`. */
    fun random(): Double {
        val a = nextWord() ushr MANTISSA_SHIFT_A
        val b = nextWord() ushr MANTISSA_SHIFT_B
        return (a * TWO_POW_26 + b) * (1.0 / TWO_POW_53)
    }

    private fun getrandbits(k: Int): Long = nextWord() ushr (WORD_BITS - k)

    /** Uniform integer in [0, n), as CPython's `_randbelow_with_getrandbits`. */
    fun randbelow(n: Int): Int {
        require(n > 0) { "randbelow needs n > 0" }
        val k = WORD_BITS - Integer.numberOfLeadingZeros(n)
        var r = getrandbits(k)
        while (r >= n) {
            r = getrandbits(k)
        }
        return r.toInt()
    }

    /** `randrange(start, stop, step)` with a positive step, as CPython 3.13. */
    fun randrange(
        start: Int,
        stop: Int,
        step: Int = 1,
    ): Int {
        val width = stop - start
        if (step == 1 && width > 0) return start + randbelow(width)
        require(step > 0) { "only positive steps are used by the generator" }
        val n = (width + step - 1) / step
        require(n > 0) { "empty range" }
        return start + step * randbelow(n)
    }

    /** `randint(a, b)`: both ends included. */
    fun randint(
        a: Int,
        b: Int,
    ): Int = randrange(a, b + 1)

    /** `choice(seq)`. */
    fun <T> choice(items: List<T>): T {
        require(items.isNotEmpty()) { "cannot choose from an empty sequence" }
        return items[randbelow(items.size)]
    }

    /** `sample(population, k)`: the same algorithm and draws as CPython 3.13. */
    fun <T> sample(
        population: List<T>,
        k: Int,
    ): List<T> {
        val n = population.size
        require(k in 0..n) { "sample larger than population" }
        val result = ArrayList<T>(k)
        if (n <= sampleSetSize(k)) {
            val pool = population.toMutableList()
            for (i in 0 until k) {
                val j = randbelow(n - i)
                result += pool[j]
                pool[j] = pool[n - i - 1]
            }
        } else {
            val selected = HashSet<Int>()
            for (i in 0 until k) {
                var j = randbelow(n)
                while (j in selected) {
                    j = randbelow(n)
                }
                selected += j
                result += population[j]
            }
        }
        return result
    }
}

/** The pool-versus-set threshold of CPython's `sample`. */
private fun sampleSetSize(k: Int): Int {
    var setsize = SAMPLE_SETSIZE_BASE
    if (k > SAMPLE_SMALL_K) {
        setsize += Math.pow(SAMPLE_LOG_BASE, ceil(ln(k * SAMPLE_POOL_FACTOR) / ln(SAMPLE_LOG_BASE))).toInt()
    }
    return setsize
}

/** CPython seeds an int with its absolute value split into 32-bit little-endian words. */
private fun wordsOf(seed: Long): LongArray {
    if (seed == 0L) return longArrayOf(0L)
    val words = ArrayList<Long>()
    var rest = seed
    while (rest > 0) {
        words += rest and WORD_MASK
        rest = rest ushr WORD_BITS
    }
    return words.toLongArray()
}

private fun twist(
    current: Long,
    next: Long,
): Long {
    val y = (current and UPPER_MASK) or (next and LOWER_MASK)
    return (y ushr 1) xor (if (y and 1L != 0L) MATRIX_A else 0L)
}

private fun initGenrand(
    mt: LongArray,
    s: Long,
) {
    mt[0] = s and WORD_MASK
    for (i in 1 until STATE_SIZE) {
        val prev = mt[i - 1]
        mt[i] = (INIT_MULTIPLIER * (prev xor (prev ushr PREVIOUS_SHIFT)) + i) and WORD_MASK
    }
}

private fun initByArray(
    mt: LongArray,
    key: LongArray,
) {
    initGenrand(mt, INIT_SEED)
    var i = 1
    var j = 0
    var k = maxOf(STATE_SIZE, key.size)
    while (k > 0) {
        val prev = mt[i - 1]
        mt[i] = ((mt[i] xor ((prev xor (prev ushr PREVIOUS_SHIFT)) * KEY_MULTIPLIER)) + key[j] + j) and WORD_MASK
        i++
        j++
        if (i >= STATE_SIZE) {
            mt[0] = mt[STATE_SIZE - 1]
            i = 1
        }
        if (j >= key.size) j = 0
        k--
    }
    k = STATE_SIZE - 1
    while (k > 0) {
        val prev = mt[i - 1]
        mt[i] = ((mt[i] xor ((prev xor (prev ushr PREVIOUS_SHIFT)) * SHUFFLE_MULTIPLIER)) - i) and WORD_MASK
        i++
        if (i >= STATE_SIZE) {
            mt[0] = mt[STATE_SIZE - 1]
            i = 1
        }
        k--
    }
    mt[0] = TOP_BIT
}
