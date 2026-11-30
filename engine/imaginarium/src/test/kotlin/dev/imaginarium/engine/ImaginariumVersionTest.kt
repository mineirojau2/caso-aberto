package dev.imaginarium.engine

import org.junit.Assert.assertEquals
import org.junit.Test

class ImaginariumVersionTest {
    @Test
    fun versionIsPhase0() {
        assertEquals("0.1.0", Imaginarium.VERSION)
    }
}
