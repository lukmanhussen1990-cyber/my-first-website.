package com.imranrunner.core.tracking

import com.imranrunner.core.model.ActivityType
import kotlinx.serialization.Serializable

/** How often the phone asks for a fix, and how poor a fix may be before it is ignored. */
@Serializable
enum class AccuracyMode(
    val label: String,
    val description: String,
    val intervalMs: Long,
    /** While the screen is off, fixes may be delivered in batches this long to let the CPU sleep. */
    val maxBatchDelayMs: Long,
    /** Fixes worse than this are ignored until the signal has been weak for a while. */
    val accuracyGateM: Double,
) {
    HIGH("High accuracy", "A fix every second. Best distance and pace.", 1_000, 0, 25.0),
    BALANCED("Balanced", "A fix every 2 seconds. Good accuracy, less battery.", 2_000, 0, 35.0),
    BATTERY_SAVER("Battery saver", "A fix every 5 seconds, batched while the screen is off.", 5_000, 20_000, 50.0),
}

/** Physical limits and stop/start thresholds for one kind of movement. */
internal data class TrackingProfile(
    /** Anything faster is a GPS error, not the runner. */
    val maxSpeedMps: Double,
    /** Expected acceleration, the process noise of the position filter. */
    val accelerationSigma: Double,
    /** How far from the predicted position a real change of direction can carry someone. */
    val deviationAcceleration: Double,
    val deviationSpeedMps: Double,
    /** Below this the runner has stopped… */
    val pauseSpeedMps: Double,
    /** …and above this they are moving again. The gap between the two prevents flicker. */
    val resumeSpeedMps: Double,
    val pauseAfterMs: Long,
    val resumeAfterMs: Long,
    /** A new position must hold this long before it is believed after an implausible jump. */
    val relocateAfterMs: Long,
    /** Spacing of the points stored for the map and graphs. */
    val pointSpacingM: Double,
    /**
     * Distance is measured along chords this long. Shorter chords add up leftover GPS zig-zag;
     * longer ones cut real corners.
     */
    val chordM: Double,
) {
    companion object {
        fun of(type: ActivityType): TrackingProfile = when (type) {
            ActivityType.RUN -> TrackingProfile(
                maxSpeedMps = 11.0, accelerationSigma = 1.3, deviationAcceleration = 2.5, deviationSpeedMps = 5.0,
                pauseSpeedMps = 0.65, resumeSpeedMps = 1.0, pauseAfterMs = 5_000, resumeAfterMs = 2_000,
                relocateAfterMs = 6_000, pointSpacingM = 2.5, chordM = 8.0,
            )
            ActivityType.WALK -> TrackingProfile(
                maxSpeedMps = 5.0, accelerationSigma = 0.8, deviationAcceleration = 1.5, deviationSpeedMps = 3.0,
                pauseSpeedMps = 0.35, resumeSpeedMps = 0.6, pauseAfterMs = 7_000, resumeAfterMs = 3_000,
                relocateAfterMs = 7_000, pointSpacingM = 2.0, chordM = 7.0,
            )
            ActivityType.CYCLE -> TrackingProfile(
                maxSpeedMps = 30.0, accelerationSigma = 1.8, deviationAcceleration = 4.0, deviationSpeedMps = 12.0,
                pauseSpeedMps = 0.9, resumeSpeedMps = 1.5, pauseAfterMs = 5_000, resumeAfterMs = 2_000,
                relocateAfterMs = 5_000, pointSpacingM = 4.0, chordM = 16.0,
            )
        }
    }
}

/** What the runner sees as signal bars. */
@Serializable
enum class SignalQuality(
    /** How many of five bars to light. */
    val bars: Int,
    val label: String,
) {
    NONE(0, "No GPS signal"),
    POOR(1, "Weak GPS signal"),
    FAIR(3, "Fair GPS signal"),
    GOOD(4, "Good GPS signal"),
    EXCELLENT(5, "Excellent GPS signal"),
    ;

    /** Good enough to start without losing distance. */
    val isReady: Boolean get() = this >= FAIR

    companion object {
        fun fromAccuracy(accuracyM: Double?): SignalQuality = when {
            accuracyM == null || !accuracyM.isFinite() || accuracyM <= 0 -> NONE
            accuracyM <= 6 -> EXCELLENT
            accuracyM <= 12 -> GOOD
            accuracyM <= 25 -> FAIR
            accuracyM <= 100 -> POOR
            else -> NONE
        }
    }
}
