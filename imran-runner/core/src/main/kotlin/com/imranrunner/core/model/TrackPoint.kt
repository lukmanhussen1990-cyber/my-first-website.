package com.imranrunner.core.model

import kotlinx.serialization.Serializable

/** One accepted, filtered point of a recorded route. */
@Serializable
data class TrackPoint(
    val latitude: Double,
    val longitude: Double,
    val timeMs: Long,
    /** Moving time at this point; excludes every pause. */
    val movingMs: Long,
    /** Distance covered up to this point. */
    val distanceM: Double,
    val altitudeM: Double? = null,
    val speedMps: Double = 0.0,
    val accuracyM: Double = 0.0,
    val heartRate: Int? = null,
    val cadence: Int? = null,
    /** Increases after every pause. Segments are never joined by a line on the map. */
    val segment: Int = 0,
)

/** One completed kilometre or mile, or the unfinished remainder of the last one. */
@Serializable
data class Split(
    /** 1-based. */
    val index: Int,
    val distanceM: Double,
    val movingMs: Long,
    val elevationGainM: Double = 0.0,
    val averageHeartRate: Int? = null,
    val isPartial: Boolean = false,
) {
    /** Seconds per kilometre. */
    val paceSecPerKm: Double get() = if (distanceM > 0) movingMs / distanceM else Double.NaN
}

/** A lap the runner marked by hand. */
@Serializable
data class Lap(
    val index: Int,
    val distanceM: Double,
    val movingMs: Long,
    /** Where the lap ended, measured from the start of the activity. */
    val totalDistanceM: Double,
    val totalMovingMs: Long,
) {
    val paceSecPerKm: Double get() = if (distanceM > 0) movingMs / distanceM else Double.NaN
}
