package dev.imaginarium.dialogue.world

import kotlin.math.ceil
import kotlin.math.ln

private const val N = 624
private const val M = 397
private const val MATRIX_A = 0x9908b0dfL
private const val UPPER_MASK = 0x80000000L
private const val LOWER_MASK = 0x7fffffffL
private const val WORD_MASK = 0xffffffffL
private const val SAMPLE_SETSIZE_BASE = 21
private const val SAMPLE_SMALL_K = 5

/**
 * A bit-for-bit copy of CPython's `random.Random` for integer seeds (MT19937 with
 * `init_by_array`), with the methods the world generator uses: `random`, `randrange`,
 * `randint`, `choice` and `sample`. The Python generator and this class must draw the same
 * numbers in the same order, or the same seed gives a different case (CLAUDE.md rule 8).
 */
class PyRandom(seed: Long) {
    private val mt = LongArray(N)
    private var mti = N + 1

    init {
        require(seed >= 0) { "seed must not be negative: $seed" }
        initByArray(wordsOf(seed))
    }

    /** Next 32-bit output, as CPython's genrand_uint32. */
    private fun nextWord(): Long {
        if (mti >= N) {
            for (kk in 0 until N - M) {
                mt[kk] = mt[kk + M] xor twist(mt[kk], mt[kk + 1])
            }
            for (kk in N - M until N - 1) {
                mt[kk] = mt[kk + (M - N)] xor twist(mt[kk], mt[kk + 1])
            }
            mt[N - 1] = mt[M - 1] xor twist(mt[N - 1], mt[0])
            mti = 0
        }
        var y = mt[mti++]
        y = y xor (y ushr 11)
        y = y xor ((y shl 7) and 0x9d2c5680L)
        y = y xor ((y shl 15) and 0xefc60000L)
        y = y xor (y ushr 18)
        return y and WORD_MASK
    }

    private fun twist(
        current: Long,
        next: Long,
    ): Long {
        val y = (current and UPPER_MASK) or (next and LOWER_MASK)
        return (y ushr 1) xor (if (y and 1L != 0L) MATRIX_A else 0L)
    }

    private fun initGenrand(s: Long) {
        mt[0] = s and WORD_MASK
        for (i in 1 until N) {
            val prev = mt[i - 1]
            mt[i] = (1812433253L * (prev xor (prev ushr 30)) + i) and WORD_MASK
        }
        mti = N
    }

    private fun initByArray(key: LongArray) {
        initGenrand(19650218L)
        var i = 1
        var j = 0
        var k = maxOf(N, key.size)
        while (k > 0) {
            val prev = mt[i - 1]
            mt[i] = ((mt[i] xor ((prev xor (prev ushr 30)) * 1664525L)) + key[j] + j) and WORD_MASK
            i++
            j++
            if (i >= N) {
                mt[0] = mt[N - 1]
                i = 1
            }
            if (j >= key.size) j = 0
            k--
        }
        k = N - 1
        while (k > 0) {
            val prev = mt[i - 1]
            mt[i] = ((mt[i] xor ((prev xor (prev ushr 30)) * 1566083941L)) - i) and WORD_MASK
            i++
            if (i >= N) {
                mt[0] = mt[N - 1]
                i = 1
            }
            k--
        }
        mt[0] = 0x80000000L
    }

    /** Uniform float in [0, 1), as CPython's `random()`. */
    fun random(): Double {
        val a = nextWord() ushr 5
        val b = nextWord() ushr 6
        return (a * 67108864.0 + b) * (1.0 / 9007199254740992.0)
    }

    private fun getrandbits(k: Int): Long = nextWord() ushr (32 - k)

    /** Uniform integer in [0, n), as CPython's `_randbelow_with_getrandbits`. */
    fun randbelow(n: Int): Int {
        require(n > 0) { "randbelow needs n > 0" }
        val k = 32 - Integer.numberOfLeadingZeros(n)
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
        var setsize = SAMPLE_SETSIZE_BASE
        if (k > SAMPLE_SMALL_K) {
            setsize += Math.pow(4.0, ceil(ln(k * 3.0) / ln(4.0))).toInt()
        }
        if (n <= setsize) {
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

    private companion object {
        /** CPython seeds an int with its absolute value split into 32-bit little-endian words. */
        fun wordsOf(seed: Long): LongArray {
            if (seed == 0L) return longArrayOf(0L)
            val words = ArrayList<Long>()
            var rest = seed
            while (rest > 0) {
                words += rest and WORD_MASK
                rest = rest ushr 32
            }
            return words.toLongArray()
        }
    }
}
