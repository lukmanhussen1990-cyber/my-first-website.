package com.imranrunner.core.model

/**
 * One raw position fix, exactly as the phone reported it.
 *
 * [elapsedMs] is a monotonic clock (Android's elapsedRealtime) and is the only clock used for
 * durations: the wall clock in [timeMs] can jump when the network corrects it mid-run.
 */
data class LocationSample(
    val latitude: Double,
    val longitude: Double,
    val timeMs: Long,
    val elapsedMs: Long,
    /** Radius of 68 % confidence, metres. */
    val accuracyM: Double,
    val altitudeM: Double? = null,
    val verticalAccuracyM: Double? = null,
    /** Doppler speed. Far steadier than differencing positions. */
    val speedMps: Double? = null,
    val speedAccuracyMps: Double? = null,
    val bearingDeg: Double? = null,
    val bearingAccuracyDeg: Double? = null,
    val isMock: Boolean = false,
)
