package dev.imaginarium.spike.vad

import android.app.Activity
import android.app.ActivityManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Build

/** Device facts and battery state for the spike file. Same meaning as in the bench activity. */
object SpikeDevice {
    data class BatteryReading(
        val pct: Int,
        val tempC: Double,
        val charging: Boolean,
    )

    fun readBattery(activity: Activity): BatteryReading {
        val intent = activity.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = intent?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = intent?.getIntExtra(BatteryManager.EXTRA_SCALE, PERCENT) ?: PERCENT
        val batteryStatus = intent?.getIntExtra(BatteryManager.EXTRA_STATUS, -1) ?: -1
        val tenths = intent?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0
        return BatteryReading(
            pct = if (level < 0 || scale <= 0) -1 else level * PERCENT / scale,
            tempC = tenths / TENTHS_PER_DEGREE,
            charging =
                batteryStatus == BatteryManager.BATTERY_STATUS_CHARGING ||
                    batteryStatus == BatteryManager.BATTERY_STATUS_FULL,
        )
    }

    @Suppress("DEPRECATION")
    fun appInfo(activity: Activity): Pair<String, Int> {
        val info = activity.packageManager.getPackageInfo(activity.packageName, 0)
        return Pair(info.versionName ?: "unknown", info.versionCode)
    }

    fun chipName(): String {
        val newer = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
        return if (newer) Build.SOC_MODEL else Build.HARDWARE
    }

    fun ramGb(activity: Activity): Double {
        val info = ActivityManager.MemoryInfo()
        (activity.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
        return Math.round(info.totalMem / BYTES_PER_GIB * GB_ROUNDING) / GB_ROUNDING
    }

    private const val PERCENT = 100
    private const val TENTHS_PER_DEGREE = 10.0
    private const val BYTES_PER_GIB = 1024.0 * 1024.0 * 1024.0
    private const val GB_ROUNDING = 10.0
}
