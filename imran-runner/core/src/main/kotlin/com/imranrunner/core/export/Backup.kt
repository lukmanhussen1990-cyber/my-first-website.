package com.imranrunner.core.export

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.TrackPoint
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlin.math.roundToLong

/**
 * The backup file is a ZIP: `manifest.json`, `photo.jpg` when there is one, and one JSON file per
 * activity. Each activity is written and read on its own, so years of runs never have to fit in memory.
 */
@Serializable
data class BackupManifest(
    val format: String = FORMAT,
    val version: Int = VERSION,
    val createdAtMs: Long,
    val appVersion: String,
    val activityCount: Int,
    /** Profile and settings exactly as the app stores them. */
    val profile: String? = null,
    val settings: String? = null,
) {
    /** Null when it can be restored, otherwise the reason it cannot. */
    fun problem(): String? = when {
        format != FORMAT -> "This file is not an IMRAN RUNNER backup."
        version > VERSION -> "This backup was made by a newer version of the app. Update the app first."
        else -> null
    }

    companion object {
        const val FORMAT = "imran-runner-backup"
        const val VERSION = 1
        const val MANIFEST_ENTRY = "manifest.json"
        const val PHOTO_ENTRY = "photo.jpg"
        const val ACTIVITY_PREFIX = "activities/"
    }
}

@Serializable
data class BackupActivity(
    val uuid: String,
    val type: ActivityType,
    val title: String,
    val notes: String = "",
    val startedAtMs: Long,
    val endedAtMs: Long,
    val zoneOffsetSeconds: Int,
    val distanceM: Double,
    val movingMs: Long,
    val elapsedMs: Long,
    val calories: Double = 0.0,
    val elevationGainM: Double = 0.0,
    val elevationLossM: Double = 0.0,
    val maxSpeedMps: Double = 0.0,
    val averageHeartRate: Int? = null,
    val maxHeartRate: Int? = null,
    val steps: Int? = null,
    val goal: RunGoal = RunGoal.Open,
    val laps: List<Lap> = emptyList(),
    val track: BackupTrack = BackupTrack(),
)

/** Points stored column by column as scaled integers; about a quarter of the size of plain objects. */
@Serializable
data class BackupTrack(
    @SerialName("lat") val latitudeE7: List<Long> = emptyList(),
    @SerialName("lon") val longitudeE7: List<Long> = emptyList(),
    @SerialName("t") val timeMs: List<Long> = emptyList(),
    @SerialName("m") val movingMs: List<Long> = emptyList(),
    @SerialName("d") val distanceCm: List<Long> = emptyList(),
    @SerialName("v") val speedMmps: List<Long> = emptyList(),
    @SerialName("acc") val accuracyDm: List<Long> = emptyList(),
    @SerialName("ele") val altitudeDm: List<Long?> = emptyList(),
    @SerialName("hr") val heartRate: List<Int?> = emptyList(),
    @SerialName("cad") val cadence: List<Int?> = emptyList(),
    @SerialName("seg") val segment: List<Int> = emptyList(),
) {
    fun toPoints(): List<TrackPoint> {
        val n = latitudeE7.size
        require(listOf(longitudeE7.size, timeMs.size, movingMs.size, distanceCm.size, speedMmps.size, accuracyDm.size, altitudeDm.size, heartRate.size, cadence.size, segment.size).all { it == n }) {
            "The recorded route in this backup is damaged."
        }
        return List(n) { i ->
            TrackPoint(
                latitude = latitudeE7[i] / 1e7,
                longitude = longitudeE7[i] / 1e7,
                timeMs = timeMs[i],
                movingMs = movingMs[i],
                distanceM = distanceCm[i] / 100.0,
                altitudeM = altitudeDm[i]?.let { it / 10.0 },
                speedMps = speedMmps[i] / 1_000.0,
                accuracyM = accuracyDm[i] / 10.0,
                heartRate = heartRate[i],
                cadence = cadence[i],
                segment = segment[i],
            )
        }
    }

    companion object {
        fun of(points: List<TrackPoint>) = BackupTrack(
            latitudeE7 = points.map { (it.latitude * 1e7).roundToLong() },
            longitudeE7 = points.map { (it.longitude * 1e7).roundToLong() },
            timeMs = points.map { it.timeMs },
            movingMs = points.map { it.movingMs },
            distanceCm = points.map { (it.distanceM * 100).roundToLong() },
            speedMmps = points.map { (it.speedMps * 1_000).roundToLong() },
            accuracyDm = points.map { (it.accuracyM * 10).roundToLong() },
            altitudeDm = points.map { p -> p.altitudeM?.let { (it * 10).roundToLong() } },
            heartRate = points.map { it.heartRate },
            cadence = points.map { it.cadence },
            segment = points.map { it.segment },
        )
    }
}

object BackupJson {
    /** Unknown keys are ignored, so a newer minor version can still be read. */
    val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }
}

/** The spreadsheet inside "Export my data". */
object ActivitiesCsv {
    const val HEADER = "started_at,type,title,distance_m,moving_seconds,elapsed_seconds,calories_kcal,elevation_gain_m,max_speed_mps,average_heart_rate,steps,notes"

    fun row(
        startedAt: String, type: ActivityType, title: String, distanceM: Double, movingMs: Long, elapsedMs: Long, calories: Double,
        elevationGainM: Double, maxSpeedMps: Double, averageHeartRate: Int?, steps: Int?, notes: String,
    ): String = listOf(
        startedAt, type.name.lowercase(), quote(title), "%.1f".format(java.util.Locale.US, distanceM), (movingMs / 1_000).toString(), (elapsedMs / 1_000).toString(),
        "%.0f".format(java.util.Locale.US, calories), "%.0f".format(java.util.Locale.US, elevationGainM), "%.2f".format(java.util.Locale.US, maxSpeedMps),
        averageHeartRate?.toString().orEmpty(), steps?.toString().orEmpty(), quote(notes),
    ).joinToString(",")

    /** A leading = + - or @ would run as a formula in a spreadsheet, so it is neutralised. */
    private fun quote(text: String): String {
        val safe = if (text.firstOrNull() in setOf('=', '+', '-', '@', '\t', '\r')) "'$text" else text
        return "\"" + safe.replace("\"", "\"\"") + "\""
    }
}
