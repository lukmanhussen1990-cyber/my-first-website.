package com.imranrunner.core.tracking

import com.imranrunner.core.geo.Geodesy

/**
 * Decides whether the runner is moving, using both instantaneous speed and net displacement over a
 * few seconds. Requiring the two to agree keeps GPS wander at a traffic light from looking like
 * slow running, and keeps a single slow reading from looking like a stop.
 */
internal class MotionDetector(private val profile: TrackingProfile) {
    enum class State { MOVING, STOPPING, STOPPED, STARTING }

    enum class Change { NONE, STOPPED, STARTED }

    data class Fix(val elapsedMs: Long, val latitude: Double, val longitude: Double)

    private val window = ArrayDeque<Fix>()

    var state = State.MOVING
        private set

    /** When the runner actually stopped or set off, before it could be confirmed. */
    lateinit var since: Fix
        private set

    /** Forgets recent movement. [stopped] keeps an auto-paused activity waiting for real movement. */
    fun reset(stopped: Boolean = false) {
        window.clear()
        state = if (stopped) State.STOPPED else State.MOVING
    }

    /** [dopplerMps] is the phone's own speed measurement, or null when it has none. */
    fun update(fix: Fix, dopplerMps: Double?): Change {
        window.addLast(fix)
        while (window.size > 2 && fix.elapsedMs - window[1].elapsedMs >= WINDOW_MS) window.removeFirst()
        val oldest = window.first()
        val span = (fix.elapsedMs - oldest.elapsedMs) / 1_000.0
        val net = if (span >= 2.0) {
            Geodesy.distance(oldest.latitude, oldest.longitude, fix.latitude, fix.longitude) / span
        } else {
            dopplerMps ?: return Change.NONE
        }

        val slow = if (dopplerMps != null) {
            // Doppler reacts within a second; the window still contains movement from before the stop.
            dopplerMps < profile.pauseSpeedMps
        } else {
            net < profile.pauseSpeedMps
        }
        val fast = if (dopplerMps != null) {
            dopplerMps >= profile.resumeSpeedMps && (span < 2.0 || net >= profile.resumeSpeedMps * 0.25)
        } else {
            net >= profile.resumeSpeedMps
        }

        when (state) {
            State.MOVING -> if (slow) {
                state = State.STOPPING
                since = fix
            }
            State.STOPPING -> when {
                !slow -> state = State.MOVING
                fix.elapsedMs - since.elapsedMs >= profile.pauseAfterMs -> {
                    state = State.STOPPED
                    return Change.STOPPED
                }
            }
            State.STOPPED -> if (fast) {
                state = State.STARTING
                since = if (dopplerMps == null) oldest else fix
                if (fix.elapsedMs - since.elapsedMs >= profile.resumeAfterMs) return started()
            }
            State.STARTING -> when {
                !fast -> state = State.STOPPED
                fix.elapsedMs - since.elapsedMs >= profile.resumeAfterMs -> return started()
            }
        }
        return Change.NONE
    }

    private fun started(): Change {
        state = State.MOVING
        return Change.STARTED
    }

    private companion object {
        const val WINDOW_MS = 6_000L
    }
}
