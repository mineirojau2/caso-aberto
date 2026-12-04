package dev.imaginarium.dialogue.world

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Parity with the Python generator. The fixture is written by
 * training/caso_training/world/export_parity.py (SYNTHETIC: generated data, not a measurement).
 */
class WorldParityTest {
    // Nulls and defaults are written out, as Python writes them (secret: null, motive: null).
    private val json =
        Json {
            encodeDefaults = true
            explicitNulls = true
        }

    private fun fixture(): JsonObject {
        val resource =
            checkNotNull(javaClass.classLoader.getResource("world/python_cases.json")) {
                "missing world/python_cases.json"
            }
        return json.parseToJsonElement(resource.readText(Charsets.UTF_8)).jsonObject
    }

    private fun pythonCases(): List<Pair<Int, JsonObject>> =
        (fixture().getValue("cases") as JsonArray).map { element ->
            val obj = element.jsonObject
            obj.getValue("seed").jsonPrimitive.int to obj
        }

    @Test
    fun everyFixtureSeedGivesTheSameCaseAsPython() {
        val cases = pythonCases()
        assertEquals(61, cases.size)
        for ((seed, obj) in cases) {
            val kotlinSpec = json.encodeToJsonElement(WorldSpec.serializer(), generateCase(seed))
            assertEquals("seed $seed differs from the Python generator", obj.getValue("spec"), kotlinSpec)
        }
    }

    @Test
    fun everyFixtureCasePassesTheVerifierInKotlinAndPython() {
        for ((seed, obj) in pythonCases()) {
            assertTrue("python verifier rejected seed $seed", obj.getValue("verifier_ok").jsonPrimitive.boolean)
            val result = verifyCase(generateCase(seed))
            assertTrue("kotlin verifier rejected seed $seed: ${result.codes}", result.ok)
        }
    }

    @Test
    fun sameSeedGivesSameCase() {
        for (seed in listOf(0, 3, 48213)) {
            assertEquals(generateCase(seed), generateCase(seed))
        }
    }

    @Test
    fun differentSeedsGiveDifferentCases() {
        assertNotEquals(generateCase(1), generateCase(2))
    }

    @Test
    fun documentShapeHasEveryCaseSpecField() {
        val spec = json.encodeToJsonElement(WorldSpec.serializer(), generateCase(48213)).jsonObject
        val expected =
            setOf(
                "schema_version",
                "seed",
                "template",
                "setting",
                "victim_or_target",
                "culprit",
                "characters",
                "timeline",
                "facts",
                "planned_lies",
                "clues",
                "solution_path",
            )
        assertEquals(expected, spec.keys)
        assertEquals("0.1", spec.getValue("schema_version").jsonPrimitive.content)
        assertEquals(48213, spec.getValue("seed").jsonPrimitive.int)
        assertTrue(spec.getValue("setting") is JsonObject)
        assertTrue(spec.getValue("facts") is JsonArray)
        val firstFact = (spec.getValue("facts") as JsonArray).first().jsonObject
        assertEquals(setOf("id", "statement", "known_by", "discoverable_via"), firstFact.keys)
    }

    @Test
    fun brokenCaseIsRejectedWithTheRightCode() {
        val spec = generateCase(3)
        // Remove the crime scene clue: the fact it supports can no longer be discovered.
        val broken = spec.copy(clues = spec.clues.drop(1))
        val result = verifyCase(broken)
        assertFalse(result.ok)
        assertTrue(DISCOVERY_MISMATCH in result.codes)
    }

    @Test
    fun timelineMissingCrimeIsRejected() {
        val spec = generateCase(3)
        val withoutCrime = spec.copy(timeline = spec.timeline.map { it.copy(action = "fica no mesmo lugar") })
        assertTrue(CRIME_EVENT in verifyCase(withoutCrime).codes)
    }
}
