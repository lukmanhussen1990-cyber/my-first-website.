package com.imranrunner.core.model

import java.time.Instant
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.ZoneOffset

/** Distances whose best time is tracked. */
enum class RecordDistance(val meters: Double, val label: String) {
    ONE_KM(1_000.0, "1 km"),
    ONE_MILE(1_609.344, "1 mile"),
    FIVE_KM(5_000.0, "5 km"),
    TEN_KM(10_000.0, "10 km"),
    HALF_MARATHON(21_097.5, "Half marathon"),
    MARATHON(42_195.0, "Marathon"),
}

/** A finished activity, reduced to what statistics, records and achievements need. */
data class RunRecord(
    val id: Long,
    val type: ActivityType,
    val startedAtMs: Long,
    /** The runner's UTC offset when the activity started, so history never shifts after travel. */
    val zoneOffsetSeconds: Int,
    val distanceM: Double,
    val movingMs: Long,
    val elapsedMs: Long = movingMs,
    val calories: Double = 0.0,
    val elevationGainM: Double = 0.0,
    val maxSpeedMps: Double = 0.0,
    val averageHeartRate: Int? = null,
    val steps: Int? = null,
    /** Fastest elapsed time, in milliseconds, over each standard distance that was covered. */
    val bestEfforts: Map<RecordDistance, Long> = emptyMap(),
) {
    val startedAt: LocalDateTime
        get() = LocalDateTime.ofInstant(Instant.ofEpochMilli(startedAtMs), ZoneOffset.ofTotalSeconds(zoneOffsetSeconds))

    val localDate: LocalDate get() = startedAt.toLocalDate()

    /** Seconds per kilometre over the whole activity, or NaN when nothing was covered. */
    val paceSecPerKm: Double get() = if (distanceM > 0) movingMs / distanceM else Double.NaN
}
