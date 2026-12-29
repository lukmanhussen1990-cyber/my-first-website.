package com.imranrunner.core.tracking

import com.imranrunner.core.geo.Geodesy
import com.imranrunner.core.geo.LocalFrame
import com.imranrunner.core.model.LocationSample
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

internal sealed interface FilterResult {
    /** [gapMs] is the time since the previous accepted fix, or 0 for the very first one. */
    data class Accepted(val latitude: Double, val longitude: Double, val speedMps: Double, val isFirst: Boolean, val gapMs: Long) : FilterResult

    /**
     * The track had drifted away from where the runner really is and has been moved.
     * [creditedDistanceM] is the most they can plausibly have covered meanwhile.
     */
    data class Relocated(val latitude: Double, val longitude: Double, val speedMps: Double, val creditedDistanceM: Double) : FilterResult

    data class Rejected(val reason: Reason) : FilterResult

    enum class Reason { INVALID, OUT_OF_ORDER, INACCURATE, JUMP }
}

/**
 * Turns raw fixes into a believable path.
 *
 * 1. Gates: invalid, late, imprecise and physically impossible fixes never reach the track.
 * 2. A constant-velocity Kalman filter fuses position with Doppler speed. Phones measure speed far
 *    more precisely than position, so this removes the side-to-side wander that makes naive trackers
 *    over-count distance.
 * 3. A jump is only believed once the new position has held for several seconds.
 */
internal class PositionFilter(private val profile: TrackingProfile, private val accuracyGateM: Double) {
    private var frame: LocalFrame? = null
    private val state = KalmanState()
    private var lastElapsedMs = 0L
    private var firstSeenMs = -1L
    private var lastRawX = 0.0
    private var lastRawY = 0.0
    private var cruiseSpeed = 0.0
    private var outliers: OutlierCluster? = null

    private class OutlierCluster(val startMs: Long, var lastMs: Long, var x: Double, var y: Double, var count: Int)

    fun reset() {
        frame = null
        firstSeenMs = -1
        outliers = null
        cruiseSpeed = 0.0
    }

    fun process(s: LocationSample): FilterResult {
        if (!Geodesy.isValid(s.latitude, s.longitude) || !s.accuracyM.isFinite() || s.accuracyM <= 0) {
            return FilterResult.Rejected(FilterResult.Reason.INVALID)
        }
        val current = frame
        if (current == null) {
            if (firstSeenMs < 0) firstSeenMs = s.elapsedMs
            if (s.accuracyM > gate(s, s.elapsedMs - firstSeenMs)) return FilterResult.Rejected(FilterResult.Reason.INACCURATE)
            restartAt(s)
            return accepted(isFirst = true, gapMs = 0)
        }

        val gapMs = s.elapsedMs - lastElapsedMs
        if (gapMs <= 0) return FilterResult.Rejected(FilterResult.Reason.OUT_OF_ORDER)
        if (s.accuracyM > gate(s, gapMs)) return FilterResult.Rejected(FilterResult.Reason.INACCURATE)

        val dt = gapMs / 1_000.0
        val x = current.east(s.longitude)
        val y = current.north(s.latitude)

        // After a long silence the prediction is worthless; only the overall speed can be judged.
        if (gapMs > LONG_GAP_MS) {
            val travelled = hypot(x - state.x, y - state.y)
            if ((travelled - s.accuracyM) / dt > profile.maxSpeedMps) return outlier(s, x, y)
            restartAt(s)
            return accepted(isFirst = false, gapMs = gapMs)
        }

        val deviation = hypot(x - (state.x + state.vx * dt), y - (state.y + state.vy * dt))
        val allowed = 3.0 + 2.5 * s.accuracyM +
            min(0.5 * profile.deviationAcceleration * dt * dt, profile.deviationSpeedMps * dt)
        val impliedSpeed = (hypot(x - lastRawX, y - lastRawY) - s.accuracyM) / dt
        if (deviation > allowed || impliedSpeed > profile.maxSpeedMps) return outlier(s, x, y)

        outliers = null
        state.predict(dt, profile.accelerationSigma)
        state.updatePosition(x, y, positionVariance(s.accuracyM))
        fuseSpeed(s)
        remember(s, x, y)
        recentreIfFar()
        return accepted(isFirst = false, gapMs = gapMs)
    }

    private fun accepted(isFirst: Boolean, gapMs: Long): FilterResult {
        val f = checkNotNull(frame)
        val speed = min(hypot(state.vx, state.vy), profile.maxSpeedMps)
        val dt = min(gapMs, LONG_GAP_MS) / 1_000.0
        cruiseSpeed += (speed - cruiseSpeed) * (1 - exp(-dt / CRUISE_TIME_CONSTANT_S))
        return FilterResult.Accepted(f.latitude(state.y), f.longitude(state.x), speed, isFirst, gapMs)
    }

    private fun outlier(s: LocationSample, x: Double, y: Double): FilterResult {
        val c = outliers
        val follows = c != null && s.elapsedMs > c.lastMs &&
            (hypot(x - c.x, y - c.y) - s.accuracyM) / ((s.elapsedMs - c.lastMs) / 1_000.0) <= profile.maxSpeedMps
        if (c == null || !follows) {
            outliers = OutlierCluster(s.elapsedMs, s.elapsedMs, x, y, 1)
            return FilterResult.Rejected(FilterResult.Reason.JUMP)
        }
        c.lastMs = s.elapsedMs
        c.x = x
        c.y = y
        c.count++
        if (c.count < 3 || s.elapsedMs - c.startMs < profile.relocateAfterMs) return FilterResult.Rejected(FilterResult.Reason.JUMP)

        // The "jump" has held: the old track was wrong. Move over, crediting only a believable distance.
        val seconds = (s.elapsedMs - lastElapsedMs) / 1_000.0
        val straight = hypot(x - state.x, y - state.y)
        val credited = min(straight, cruiseSpeed * 1.3 * seconds)
        val keptCruise = cruiseSpeed
        restartAt(s)
        cruiseSpeed = keptCruise
        val f = checkNotNull(frame)
        return FilterResult.Relocated(f.latitude(state.y), f.longitude(state.x), hypot(state.vx, state.vy), credited)
    }

    private fun restartAt(s: LocationSample) {
        frame = LocalFrame(s.latitude, s.longitude)
        state.start(0.0, 0.0, positionVariance(s.accuracyM), START_SPEED_VARIANCE)
        fuseSpeed(s)
        outliers = null
        remember(s, 0.0, 0.0)
    }

    private fun remember(s: LocationSample, x: Double, y: Double) {
        lastElapsedMs = s.elapsedMs
        lastRawX = x
        lastRawY = y
    }

    private fun fuseSpeed(s: LocationSample) {
        val speed = s.speedMps ?: return
        if (!speed.isFinite() || speed < 0 || speed > profile.maxSpeedMps * 1.5) return
        val sigma = max(s.speedAccuracyMps?.takeIf { it.isFinite() && it > 0 } ?: 0.6, 0.25)
        if (sigma > 3.0) return
        if (speed < STANDSTILL_MPS) {
            state.updateVelocity(0.0, 0.0, sigma * sigma)
            return
        }
        val bearing = s.bearingDeg?.takeIf { it.isFinite() } ?: return
        val bearingSigma = max(s.bearingAccuracyDeg?.takeIf { it.isFinite() && it > 0 } ?: 10.0, 4.0) * PI / 180
        val sideways = speed * min(bearingSigma, 1.0)
        val rad = bearing * PI / 180
        state.updateVelocity(speed * sin(rad), speed * cos(rad), sigma * sigma + sideways * sideways)
    }

    /**
     * Android reports a 68 % radius; 1.51 converts it to one axis. Consecutive GPS errors are strongly
     * correlated, so each fix carries less news than its accuracy suggests: hence the inflation.
     */
    private fun positionVariance(accuracyM: Double): Double {
        val sigma = max(accuracyM, 3.0) / 1.51 * CORRELATION_INFLATION
        return sigma * sigma
    }

    /**
     * The worst accuracy still accepted. A fix with a precise Doppler speed comes from satellites, so
     * once tracking it is used even when its position is rough: the filter gives the position little
     * weight and the speed a lot. Wi-Fi and cell positions have no speed and face the strict gate,
     * which widens the longer nothing usable arrives, because a rough position beats no position.
     */
    private fun gate(s: LocationSample, sinceMs: Long): Double {
        val speedAccuracy = s.speedAccuracyMps
        val fromSatellites = s.speedMps != null && speedAccuracy != null && speedAccuracy > 0 && speedAccuracy <= 1.0
        if (frame != null && fromSatellites) return WORST_ACCURACY_M
        return min(accuracyGateM + 2.0 * max(0.0, sinceMs / 1_000.0 - 5.0), WORST_ACCURACY_M)
    }

    /** The speed the runner has been keeping lately, m/s. */
    val recentCruiseSpeed: Double get() = cruiseSpeed

    /** Keeps the flat frame small enough for its error to stay negligible. */
    private fun recentreIfFar() {
        val f = checkNotNull(frame)
        if (hypot(state.x, state.y) < 2_000) return
        val next = LocalFrame(f.latitude(state.y), f.longitude(state.x))
        lastRawX -= state.x
        lastRawY -= state.y
        state.x = 0.0
        state.y = 0.0
        frame = next
    }

    /** Constant-velocity model. Both axes share one covariance because their noise is identical. */
    private class KalmanState {
        var x = 0.0
        var y = 0.0
        var vx = 0.0
        var vy = 0.0
        private var pp = 0.0
        private var pv = 0.0
        private var vv = 0.0

        fun start(x: Double, y: Double, positionVariance: Double, velocityVariance: Double) {
            this.x = x
            this.y = y
            vx = 0.0
            vy = 0.0
            pp = positionVariance
            pv = 0.0
            vv = velocityVariance
        }

        fun predict(dt: Double, accelerationSigma: Double) {
            x += vx * dt
            y += vy * dt
            val q = accelerationSigma * accelerationSigma
            val dt2 = dt * dt
            pp += 2 * dt * pv + dt2 * vv + q * dt2 * dt2 / 4
            pv += dt * vv + q * dt2 * dt / 2
            vv += q * dt2
        }

        fun updatePosition(mx: Double, my: Double, variance: Double) {
            val s = pp + variance
            val kp = pp / s
            val kv = pv / s
            val ix = mx - x
            val iy = my - y
            x += kp * ix
            y += kp * iy
            vx += kv * ix
            vy += kv * iy
            vv -= kv * pv
            pv *= 1 - kp
            pp *= 1 - kp
        }

        fun updateVelocity(mvx: Double, mvy: Double, variance: Double) {
            val s = vv + variance
            val kp = pv / s
            val kv = vv / s
            val ix = mvx - vx
            val iy = mvy - vy
            x += kp * ix
            y += kp * iy
            vx += kv * ix
            vy += kv * iy
            pp -= kp * pv
            pv *= 1 - kv
            vv *= 1 - kv
        }
    }

    companion object {
        const val LONG_GAP_MS = 10_000L
        private const val WORST_ACCURACY_M = 70.0
        private const val START_SPEED_VARIANCE = 9.0
        private const val STANDSTILL_MPS = 0.3
        private const val CORRELATION_INFLATION = 2.0
        private const val CRUISE_TIME_CONSTANT_S = 20.0
    }
}
