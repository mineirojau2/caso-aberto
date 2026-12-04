package com.casoaberto.engine.orchestrator

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class DeviceProfileTest {
    private val config = ProfileConfig()

    private fun sample(
        ram: Int = 8_192,
        temp: Float = 30f,
        battery: Int = 80,
        charging: Boolean = true,
    ) = DeviceSample(ram, temp, battery, charging)

    @Test
    fun ramSelectsTheStartingProfile() {
        assertEquals(DeviceLevel.ECONOMY, DeviceProfileController(config, sample(ram = 4_096)).level)
        assertEquals(DeviceLevel.STANDARD, DeviceProfileController(config, sample(ram = 8_192)).level)
        assertEquals(DeviceLevel.HIGH, DeviceProfileController(config, sample(ram = 12_288)).level)
    }

    @Test
    fun heatDowngradesAtOnceAndCriticalHeatDropsToTheFloor() {
        val c = DeviceProfileController(config, sample(ram = 12_288))
        assertEquals(DeviceLevel.STANDARD, c.update(sample(ram = 12_288, temp = 43f)))
        assertEquals(DeviceLevel.ECONOMY, c.update(sample(ram = 12_288, temp = 47f)))
    }

    @Test
    fun upgradeNeedsAColdDeviceAndMovesOneLevelAtATime() {
        val c = DeviceProfileController(config, sample(ram = 12_288))
        c.update(sample(ram = 12_288, temp = 43f)) // HIGH -> STANDARD
        assertEquals(DeviceLevel.STANDARD, c.update(sample(ram = 12_288, temp = 41f))) // inside hysteresis band
        assertEquals(DeviceLevel.HIGH, c.update(sample(ram = 12_288, temp = 38f))) // cool: one step up
    }

    @Test
    fun lowBatteryOnBatteryPowerDowngradesAndPluggingInRestoresOneLevel() {
        val c = DeviceProfileController(config, sample(ram = 12_288, charging = false, battery = 80))
        assertEquals(DeviceLevel.STANDARD, c.update(sample(ram = 12_288, charging = false, battery = 14)))
        // Charging is not a pressure, and a cool device may step up one level.
        assertEquals(DeviceLevel.HIGH, c.update(sample(ram = 12_288, charging = true, battery = 14)))
    }

    @Test
    fun economyHasNoAnticipationAndUsesSimpleVoice() {
        val eco = LevelSettings.of(DeviceLevel.ECONOMY)
        assertFalse(eco.anticipationEnabled)
        assertEquals(VoiceQuality.SIMPLE, eco.voiceQuality)
        assertTrue(LevelSettings.of(DeviceLevel.STANDARD).anticipationEnabled)
    }
}
