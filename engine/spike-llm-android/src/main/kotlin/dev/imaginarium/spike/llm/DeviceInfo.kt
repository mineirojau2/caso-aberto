package dev.imaginarium.spike.llm

import android.os.Build

/** Device identity for every measurement report, so a run can be tied to its phone. */
object DeviceInfo {
    fun line(): String =
        "${Build.MANUFACTURER} ${Build.MODEL}, Android ${Build.VERSION.RELEASE} " +
            "(API ${Build.VERSION.SDK_INT}), ${Build.SUPPORTED_ABIS.firstOrNull()}"
}
