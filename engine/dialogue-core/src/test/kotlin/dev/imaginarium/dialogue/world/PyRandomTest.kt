package dev.imaginarium.dialogue.world

import org.junit.Assert.assertEquals
import org.junit.Test

/** Reference values printed by CPython 3.13 (`random.Random`). The generator depends on them. */
class PyRandomTest {
    @Test
    fun randomMatchesCPythonForSmallSeed() {
        val rng = PyRandom(3)
        assertEquals(0.23796462709189137, rng.random(), 0.0)
        assertEquals(0.5442292252959519, rng.random(), 0.0)
    }

    @Test
    fun randrangeMatchesCPython() {
        val rng = PyRandom(3)
        val drawn = (1..8).map { rng.randrange(0, 3) }
        assertEquals(listOf(0, 2, 2, 0, 1, 2, 1, 2), drawn)
    }

    @Test
    fun seedAboveThirtyTwoBitsUsesTwoWords() {
        val rng = PyRandom(12345678901L)
        assertEquals(0.9460118159397316, rng.random(), 0.0)
        assertEquals(1240, rng.randrange(19 * 60, 22 * 60 + 1, 5))
    }

    @Test
    fun sampleSmallPopulationMatchesCPython() {
        val rng = PyRandom(7)
        assertEquals(listOf(20, 9, 25, 3, 4, 34, 6), rng.sample((0 until 40).toList(), 7))
        assertEquals(listOf(11, 18, 1), rng.sample((0 until 30).toList(), 3))
    }

    @Test
    fun sampleLargePopulationUsesSetPathLikeCPython() {
        assertEquals(listOf(41, 19, 50), PyRandom(7).sample((0 until 100).toList(), 3))
        assertEquals(listOf(6, 11, 3, 2, 9, 1), PyRandom(99).sample((0 until 12).toList(), 6))
    }

    @Test
    fun zeroSeedMatchesCPython() {
        assertEquals(0.8444218515250481, PyRandom(0).random(), 0.0)
    }
}
