package dev.imaginarium.sample.bench

/** Everything the export file needs that is not a sample or a marker. */
data class BenchExportMeta(
    val packageName: String,
    val versionName: String,
    val versionCode: Int,
    val buildType: String,
    val gitCommit: String,
    val deviceModel: String,
    val android: String,
    val sdk: Int,
    val chip: String,
    val ramGb: Double,
    val scenarioId: String,
    val scenarioSha256: String,
    val scenarioDurationS: Int,
    val startedUtc: String,
    val durationS: Double,
    val completed: Boolean,
    val batteryStartPct: Int,
    val chargingAtStart: Boolean,
    val deviations: List<String>,
)

private const val MARKER_TIME_DECIMALS = 3

/**
 * Writes the `caso-bench-session` version 1 file (docs/device_lab.md). The keys and types
 * must match `bench/caso_bench/export.py`.
 */
fun buildExportJson(
    meta: BenchExportMeta,
    samples: List<BenchSample>,
    markers: List<BenchMarker>,
    spikeJson: String? = null,
): String {
    val sb = StringBuilder()
    sb.append("{\n")
    sb.append("  \"format\": \"caso-bench-session\",\n")
    sb.append("  \"format_version\": 1,\n")
    sb.append("  \"app\": {")
    sb.append("\"package\": ${jsonString(meta.packageName)}, ")
    sb.append("\"version_name\": ${jsonString(meta.versionName)}, ")
    sb.append("\"version_code\": ${meta.versionCode}, ")
    sb.append("\"build_type\": ${jsonString(meta.buildType)}, ")
    sb.append("\"git_commit\": ${jsonString(meta.gitCommit)}},\n")
    sb.append("  \"device\": {")
    sb.append("\"model\": ${jsonString(meta.deviceModel)}, ")
    sb.append("\"android\": ${jsonString(meta.android)}, ")
    sb.append("\"sdk\": ${meta.sdk}, ")
    sb.append("\"chip\": ${jsonString(meta.chip)}, ")
    sb.append("\"ram_gb\": ${jsonNumber(meta.ramGb, 1)}},\n")
    sb.append("  \"scenario\": {")
    sb.append("\"id\": ${jsonString(meta.scenarioId)}, ")
    sb.append("\"sha256\": ${jsonString(meta.scenarioSha256)}, ")
    sb.append("\"duration_s\": ${meta.scenarioDurationS}},\n")
    sb.append("  \"started_utc\": ${jsonString(meta.startedUtc)},\n")
    sb.append("  \"duration_s\": ${jsonNumber(meta.durationS, 1)},\n")
    sb.append("  \"completed\": ${meta.completed},\n")
    sb.append("  \"protocol\": {")
    sb.append("\"battery_start_pct\": ${meta.batteryStartPct}, ")
    sb.append("\"charging_at_start\": ${meta.chargingAtStart}, ")
    sb.append("\"deviations\": [${meta.deviations.joinToString(", ") { jsonString(it) }}]},\n")
    sb.append("  \"samples\": [\n")
    sb.append(
        samples.joinToString(",\n") { s ->
            "    {\"t_s\": ${jsonNumber(s.tS, 1)}, \"pss_kb\": ${s.pssKb}, \"battery_pct\": ${s.batteryPct}, " +
                "\"temp_c\": ${jsonNumber(s.tempC, 1)}, \"charging\": ${s.charging}}"
        },
    )
    sb.append("\n  ],\n")
    sb.append("  \"markers\": [\n")
    sb.append(
        markers.joinToString(",\n") { m ->
            val turn = m.turn?.toString() ?: "null"
            "    {\"t_s\": ${jsonNumber(m.tS, MARKER_TIME_DECIMALS)}, " +
                "\"event\": ${jsonString(m.event)}, \"turn\": $turn}"
        },
    )
    if (spikeJson == null) {
        sb.append("\n  ]\n")
        sb.append("}\n")
    } else {
        sb.append("\n  ],\n")
        sb.append("  \"spike\": $spikeJson\n")
        sb.append("}\n")
    }
    return sb.toString()
}
