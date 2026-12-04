package com.casoaberto.engine.orchestrator

import kotlin.math.max

enum class DeviceLevel { ECONOMY, STANDARD, HIGH }

/** One reading of the device state. Temperature in Celsius, battery in percent. */
data class DeviceSample(val ramMb: Int, val tempC: Float, val batteryPct: Int, val charging: Boolean)

/**
 * Thresholds for the profile. These defaults are placeholders, not measurements:
 * they must be calibrated on the reference devices (docs/device_lab.md) before any claim is made.
 */
data class ProfileConfig(
    val economyBelowRamMb: Int = 6_144,
    val standardBelowRamMb: Int = 10_240,
    val hotC: Float = 42f,
    val criticalC: Float = 46f,
    val lowBatteryPct: Int = 15,
    val hysteresisC: Float = 3f,
    val hysteresisBatteryPct: Int = 5,
) {
    init {
        require(economyBelowRamMb < standardBelowRamMb) { "RAM thresholds must be increasing" }
        require(hotC < criticalC) { "temperature thresholds must be increasing" }
    }
}

/** What each profile turns on. Economy = text on screen + simple voice, no anticipation. */
data class LevelSettings(
    val level: DeviceLevel,
    val anticipationEnabled: Boolean,
    val stableAfterPartials: Int,
    val sentenceBuffer: Int,
    val audioBuffer: Int,
    val voiceQuality: VoiceQuality,
) {
    companion object {
        // Fixed tuning table per profile. CLAUDE.md section 10 moves these numbers to a validated config file.
        @Suppress("MagicNumber")
        fun of(level: DeviceLevel): LevelSettings =
            when (level) {
                DeviceLevel.ECONOMY -> LevelSettings(level, false, 0, 1, 2, VoiceQuality.SIMPLE)
                DeviceLevel.STANDARD -> LevelSettings(level, true, 3, 2, 4, VoiceQuality.FULL)
                DeviceLevel.HIGH -> LevelSettings(level, true, 2, 3, 8, VoiceQuality.FULL)
            }
    }
}

/**
 * Chooses the profile from RAM at first run, then adjusts with temperature and battery.
 * Downgrades apply at once. Upgrades need a cool device (hysteresis) and move one level at a time.
 */
class DeviceProfileController(private val config: ProfileConfig, initial: DeviceSample) {
    @Volatile
    var level: DeviceLevel = levelFor(initial)
        private set

    fun update(sample: DeviceSample): DeviceLevel {
        val target = (baseLevel(sample.ramMb).ordinal - pressure(sample)).coerceIn(0, DeviceLevel.HIGH.ordinal)
        val current = level.ordinal
        val next =
            when {
                target < current -> target
                target > current && isCool(sample) -> current + 1
                else -> current
            }
        level = DeviceLevel.entries[next]
        return level
    }

    private fun levelFor(sample: DeviceSample): DeviceLevel {
        val target = (baseLevel(sample.ramMb).ordinal - pressure(sample)).coerceIn(0, DeviceLevel.HIGH.ordinal)
        return DeviceLevel.entries[target]
    }

    private fun baseLevel(ramMb: Int): DeviceLevel =
        when {
            ramMb < config.economyBelowRamMb -> DeviceLevel.ECONOMY
            ramMb < config.standardBelowRamMb -> DeviceLevel.STANDARD
            else -> DeviceLevel.HIGH
        }

    /** 0 = no pressure, 1 = one level down, 2 = critical heat (drop to the floor at once). */
    private fun pressure(sample: DeviceSample): Int {
        val thermal =
            when {
                sample.tempC >= config.criticalC -> 2
                sample.tempC >= config.hotC -> 1
                else -> 0
            }
        val battery = if (!sample.charging && sample.batteryPct <= config.lowBatteryPct) 1 else 0
        return max(thermal, battery)
    }

    private fun isCool(sample: DeviceSample): Boolean {
        val coolEnoughHeat = sample.tempC < config.hotC - config.hysteresisC
        val coolEnoughBattery =
            sample.charging ||
                sample.batteryPct > config.lowBatteryPct + config.hysteresisBatteryPct
        return coolEnoughHeat && coolEnoughBattery
    }
}
