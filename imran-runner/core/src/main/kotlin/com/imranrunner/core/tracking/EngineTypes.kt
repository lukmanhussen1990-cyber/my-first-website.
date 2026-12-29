package com.imranrunner.core.tracking

import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.BodyProfile
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.Split
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.model.UnitSystem
import kotlinx.serialization.Serializable

@Serializable
enum class Phase {
    IDLE,
    RECORDING,
    /** The runner stopped; recording resumes by itself. */
    AUTO_PAUSED,
    /** The runner pressed Pause. */
    PAUSED,
    FINISHED,
    ;

    val isActive: Boolean get() = this == RECORDING || this == AUTO_PAUSED || this == PAUSED
}

@Serializable
data class EngineConfig(
    val activity: ActivityType = ActivityType.RUN,
    val unit: UnitSystem = UnitSystem.METRIC,
    val goal: RunGoal = RunGoal.Open,
    val body: BodyProfile = BodyProfile(),
    val accuracy: AccuracyMode = AccuracyMode.HIGH,
    val autoPause: Boolean = true,
)

/** Everything the live and paused screens show, computed from sensor data at one instant. */
data class LiveStats(
    val phase: Phase = Phase.IDLE,
    val activity: ActivityType = ActivityType.RUN,
    val goal: RunGoal = RunGoal.Open,
    val distanceM: Double = 0.0,
    /** Start to now, pauses included. */
    val elapsedMs: Long = 0,
    /** Time spent moving; every pause is excluded. */
    val movingMs: Long = 0,
    /** Seconds per kilometre over the last few seconds, or null while standing still. */
    val currentPaceSecPerKm: Double? = null,
    val averagePaceSecPerKm: Double? = null,
    val currentSpeedMps: Double = 0.0,
    val averageSpeedMps: Double = 0.0,
    val maxSpeedMps: Double = 0.0,
    val calories: Double = 0.0,
    val heartRate: Int? = null,
    val averageHeartRate: Int? = null,
    val maxHeartRate: Int? = null,
    val elevationGainM: Double = 0.0,
    val elevationLossM: Double = 0.0,
    val altitudeM: Double? = null,
    /** Null when the phone has no step counter or it is not permitted. */
    val steps: Int? = null,
    val cadence: Int? = null,
    val signal: SignalQuality = SignalQuality.NONE,
    val accuracyM: Double? = null,
    val splits: List<Split> = emptyList(),
    val laps: List<Lap> = emptyList(),
    val lapDistanceM: Double = 0.0,
    val lapMovingMs: Long = 0,
    val goalProgress: Double = 0.0,
    val position: GeoPoint? = null,
    val bearingDeg: Double? = null,
) {
    val pausedMs: Long get() = (elapsedMs - movingMs).coerceAtLeast(0)
}

sealed interface EngineEvent {
    data class PointRecorded(val point: TrackPoint) : EngineEvent

    data class SplitCompleted(val split: Split, val totalDistanceM: Double, val totalMovingMs: Long) : EngineEvent

    data class LapCompleted(val lap: Lap) : EngineEvent

    data object AutoPaused : EngineEvent
    data object AutoResumed : EngineEvent
    data object GoalHalfway : EngineEvent
    data object GoalReached : EngineEvent
    data object SignalLost : EngineEvent
    data object SignalRegained : EngineEvent
}

/** Enough state to carry on after the app or the phone was killed mid-run. */
@Serializable
data class EngineCheckpoint(
    val version: Int = 1,
    val config: EngineConfig,
    val phase: Phase,
    val savedAtMs: Long,
    val startedAtMs: Long,
    val elapsedMs: Long,
    val movingMs: Long,
    val distanceM: Double,
    val segment: Int,
    val latitude: Double? = null,
    val longitude: Double? = null,
    val calories: Double = 0.0,
    val maxSpeedMps: Double = 0.0,
    val elevationGainM: Double = 0.0,
    val elevationLossM: Double = 0.0,
    val altitudeM: Double? = null,
    val heartBeatsWeighted: Double = 0.0,
    val heartWeightMs: Long = 0,
    val maxHeartRate: Int = 0,
    val steps: Int? = null,
    val splits: List<Split> = emptyList(),
    val splitStartMovingMs: Long = 0,
    val laps: List<Lap> = emptyList(),
    val lapStartDistanceM: Double = 0.0,
    val lapStartMovingMs: Long = 0,
    val halfwayAnnounced: Boolean = false,
    val goalAnnounced: Boolean = false,
)
