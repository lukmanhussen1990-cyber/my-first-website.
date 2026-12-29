package com.imranrunner.app.data.db

import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.PrimaryKey
import com.imranrunner.core.model.TrackPoint

/** Where an activity is in its life. Stored as text, so the names must never change. */
enum class ActivityStatus { RECORDING, DRAFT, SAVED }

@Entity(tableName = "activities", indices = [Index("uuid", unique = true), Index("startedAtMs")])
data class ActivityEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val uuid: String,
    val status: ActivityStatus,
    val type: String,
    val title: String,
    val notes: String,
    val startedAtMs: Long,
    val endedAtMs: Long,
    val zoneOffsetSeconds: Int,
    val distanceM: Double = 0.0,
    val movingMs: Long = 0,
    val elapsedMs: Long = 0,
    val calories: Double = 0.0,
    val elevationGainM: Double = 0.0,
    val elevationLossM: Double = 0.0,
    val maxSpeedMps: Double = 0.0,
    val averageHeartRate: Int? = null,
    val maxHeartRate: Int? = null,
    val steps: Int? = null,
    val goalType: String,
    val goalValue: Double,
    /** JSON list of laps. */
    val laps: String = "[]",
    /** The route in a few hundred points, for pictures in lists. */
    val route: String = "",
    /** JSON map from record distance to milliseconds. */
    val bestEfforts: String = "{}",
)

@Entity(
    tableName = "track_points",
    primaryKeys = ["activityId", "seq"],
    foreignKeys = [ForeignKey(ActivityEntity::class, ["id"], ["activityId"], onDelete = ForeignKey.CASCADE)],
)
data class TrackPointEntity(
    val activityId: Long,
    val seq: Int,
    val latitude: Double,
    val longitude: Double,
    val timeMs: Long,
    val movingMs: Long,
    val distanceM: Double,
    val altitudeM: Double?,
    val speedMps: Double,
    val accuracyM: Double,
    val heartRate: Int?,
    val cadence: Int?,
    val segment: Int,
) {
    fun toPoint() = TrackPoint(latitude, longitude, timeMs, movingMs, distanceM, altitudeM, speedMps, accuracyM, heartRate, cadence, segment)

    companion object {
        fun of(activityId: Long, seq: Int, p: TrackPoint) =
            TrackPointEntity(activityId, seq, p.latitude, p.longitude, p.timeMs, p.movingMs, p.distanceM, p.altitudeM, p.speedMps, p.accuracyM, p.heartRate, p.cadence, p.segment)
    }
}

/** The activity being recorded right now. There is never more than one. */
@Entity(tableName = "session", foreignKeys = [ForeignKey(ActivityEntity::class, ["id"], ["activityId"], onDelete = ForeignKey.CASCADE)], indices = [Index("activityId")])
data class SessionEntity(
    @PrimaryKey val id: Int = 1,
    val activityId: Long,
    /** The engine's state as JSON, from which it can carry on after the app was killed. */
    val checkpoint: String,
    val savedAtMs: Long,
)
