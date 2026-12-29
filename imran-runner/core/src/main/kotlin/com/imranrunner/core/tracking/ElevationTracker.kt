package com.imranrunner.core.tracking

import kotlin.math.exp
import kotlin.math.pow

/**
 * Accumulates climb and descent.
 *
 * A barometer resolves about 20 cm, so it is used whenever the phone has one. GPS altitude wanders by
 * many metres, so it is smoothed heavily and only counted once it has clearly moved; without that a
 * flat run would report a hill.
 */
internal class ElevationTracker {
    var gainM = 0.0
        private set
    var lossM = 0.0
        private set

    /** Smoothed altitude above sea level, for display and the elevation graph. */
    var altitudeM: Double? = null
        private set

    private var smoothed = Double.NaN
    private var reference = Double.NaN
    private var lastMs = 0L
    private var barometerMs = Long.MIN_VALUE / 2
    private var barometerAltitude = Double.NaN
    private var usingBarometer = false
    /** Barometric altitude depends on the weather; this pins it to GPS altitude. */
    private var barometerOffset = Double.NaN

    fun restore(gain: Double, loss: Double, altitude: Double?) {
        gainM = gain
        lossM = loss
        altitudeM = altitude
    }

    /** Forget the current level without losing the totals, e.g. after a pause. */
    fun interrupt() {
        smoothed = Double.NaN
        reference = Double.NaN
    }

    fun onPressure(hectopascals: Double, elapsedMs: Long) {
        if (hectopascals !in 300.0..1_100.0) return
        barometerAltitude = 44_330.0 * (1 - (hectopascals / STANDARD_PRESSURE).pow(1 / 5.255))
        barometerMs = elapsedMs
    }

    fun onFix(gpsAltitudeM: Double?, verticalAccuracyM: Double?, elapsedMs: Long, counting: Boolean) {
        val barometerFresh = elapsedMs - barometerMs in -2_000..5_000
        if (barometerFresh != usingBarometer) {
            usingBarometer = barometerFresh
            interrupt()
        }
        val gpsUsable = gpsAltitudeM != null && gpsAltitudeM.isFinite() &&
            (verticalAccuracyM == null || verticalAccuracyM <= MAX_VERTICAL_ERROR_M)
        if (barometerFresh) {
            if (gpsUsable) {
                val offset = gpsAltitudeM!! - barometerAltitude
                barometerOffset = if (barometerOffset.isNaN()) offset else barometerOffset + (offset - barometerOffset) * 0.02
            }
            if (counting) add(barometerAltitude, elapsedMs, BAROMETER_TIME_CONSTANT_S, BAROMETER_THRESHOLD_M)
            if (!barometerOffset.isNaN()) altitudeM = barometerAltitude + barometerOffset
        } else if (gpsUsable) {
            if (counting) add(gpsAltitudeM!!, elapsedMs, GPS_TIME_CONSTANT_S, GPS_THRESHOLD_M)
            altitudeM = if (smoothed.isNaN()) gpsAltitudeM else smoothed
        }
    }

    private fun add(altitude: Double, elapsedMs: Long, timeConstantS: Double, threshold: Double) {
        if (smoothed.isNaN()) {
            smoothed = altitude
            reference = altitude
        } else {
            val dt = ((elapsedMs - lastMs) / 1_000.0).coerceIn(0.0, 30.0)
            smoothed += (altitude - smoothed) * (1 - exp(-dt / timeConstantS))
            val change = smoothed - reference
            if (change >= threshold) {
                gainM += change
                reference = smoothed
            } else if (change <= -threshold) {
                lossM -= change
                reference = smoothed
            }
        }
        lastMs = elapsedMs
    }

    private companion object {
        const val STANDARD_PRESSURE = 1_013.25
        const val MAX_VERTICAL_ERROR_M = 15.0
        const val BAROMETER_TIME_CONSTANT_S = 4.0
        const val BAROMETER_THRESHOLD_M = 1.5
        const val GPS_TIME_CONSTANT_S = 20.0
        const val GPS_THRESHOLD_M = 6.0
    }
}
