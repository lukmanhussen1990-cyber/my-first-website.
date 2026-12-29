package com.imranrunner.app.model

import androidx.compose.runtime.Immutable
import com.imranrunner.app.ui.components.RouteShape
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.RunRecord
import java.time.LocalDate
import java.time.LocalDateTime

/** One finished activity as the screens see it. The full recorded track is loaded only when it is opened. */
@Immutable
data class Activity(
    val id: Long,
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
    val route: RouteShape = RouteShape.Empty,
    val bestEfforts: Map<RecordDistance, Long> = emptyMap(),
    /** False between finishing and pressing SAVE RUN. */
    val saved: Boolean = true,
) {
    val record: RunRecord = RunRecord(
        id, type, startedAtMs, zoneOffsetSeconds, distanceM, movingMs, elapsedMs, calories, elevationGainM, maxSpeedMps, averageHeartRate, steps, bestEfforts,
    )
    val startedAt: LocalDateTime get() = record.startedAt
    val date: LocalDate get() = record.localDate

    /** Seconds per kilometre, or null when too little was covered to say. */
    val pace: Double? get() = if (distanceM >= 10 && movingMs > 0) movingMs / distanceM else null
    val averageSpeedMps: Double get() = if (movingMs > 0) distanceM / (movingMs / 1_000.0) else 0.0

    /** Steps per minute of moving time. */
    val cadence: Int? get() = steps?.takeIf { it > 0 && movingMs > 60_000 }?.let { (it / (movingMs / 60_000.0)).toInt() }
}
