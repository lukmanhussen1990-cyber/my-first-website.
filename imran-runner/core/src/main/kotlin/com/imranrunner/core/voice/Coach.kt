package com.imranrunner.core.voice

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.Split
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.tracking.Phase
import kotlinx.serialization.Serializable
import java.util.Locale
import kotlin.math.floor
import kotlin.math.roundToInt

/** How often the coach reports. Distances are in the runner's own unit. */
@Serializable
enum class CoachInterval(val label: String, val units: Double? = null, val minutes: Int? = null) {
    HALF_UNIT("Every 0.5", units = 0.5),
    ONE_UNIT("Every 1", units = 1.0),
    TWO_UNITS("Every 2", units = 2.0),
    FIVE_UNITS("Every 5", units = 5.0),
    FIVE_MINUTES("Every 5 min", minutes = 5),
    TEN_MINUTES("Every 10 min", minutes = 10),
    ;

    fun labelFor(unit: UnitSystem): String = if (units != null) "$label ${unit.distanceLabel}" else label
}

@Serializable
data class CoachSettings(
    val enabled: Boolean = true,
    val interval: CoachInterval = CoachInterval.ONE_UNIT,
    val sayDistance: Boolean = true,
    val sayTime: Boolean = true,
    val sayAveragePace: Boolean = true,
    val saySplitPace: Boolean = false,
    val sayHeartRate: Boolean = false,
    val sayCalories: Boolean = false,
    /** Start, pause, resume, goal and signal messages. */
    val sayEvents: Boolean = true,
    /** 0.5 is slow, 1.0 normal, 1.5 fast. */
    val speechRate: Float = 1.0f,
) {
    /** "Distance, Pace, Time": the line under "Audio cues" in the profile. */
    fun summary(): String {
        if (!enabled) return "Off"
        val parts = buildList {
            if (sayDistance) add("Distance")
            if (sayAveragePace || saySplitPace) add("Pace")
            if (sayTime) add("Time")
            if (sayHeartRate) add("Heart rate")
            if (sayCalories) add("Calories")
        }
        return parts.joinToString(", ").ifEmpty { "Events only" }
    }
}

/** Decides when a progress report is due. */
class CoachScheduler(private val settings: CoachSettings, private val unit: UnitSystem, startDistanceM: Double = 0.0, startMovingMs: Long = 0) {
    private val stepM = settings.interval.units?.let(unit::toMeters)
    private val stepMs = settings.interval.minutes?.let { it * 60_000L }
    private var reported = position(startDistanceM, startMovingMs)

    /** True once each time another interval has been completed. */
    fun isDue(stats: LiveStats): Boolean {
        if (!settings.enabled || stats.phase != Phase.RECORDING) return false
        val now = position(stats.distanceM, stats.movingMs)
        if (now <= reported) return false
        reported = now
        return true
    }

    private fun position(distanceM: Double, movingMs: Long): Long = when {
        stepM != null -> floor(distanceM / stepM + 1e-9).toLong()
        stepMs != null -> movingMs / stepMs
        else -> 0
    }
}

/** The words the coach speaks, written so that a speech engine reads them naturally. */
class CoachPhrases(private val settings: CoachSettings, private val unit: UnitSystem) {

    fun progress(stats: LiveStats, lastSplit: Split? = stats.splits.lastOrNull()): String = buildList {
        if (settings.sayDistance) add("Distance, ${distance(stats.distanceM)}.")
        if (settings.sayTime) add("Time, ${duration(stats.movingMs)}.")
        if (stats.activity == ActivityType.CYCLE) {
            if (settings.sayAveragePace) add("Average speed, ${speed(stats.averageSpeedMps)}.")
        } else {
            if (settings.sayAveragePace) stats.averagePaceSecPerKm?.let { add("Average pace, ${pace(it)}.") }
            if (settings.saySplitPace) lastSplit?.let { add("Last ${unit.spokenSingular}, ${pace(it.paceSecPerKm)}.") }
        }
        if (settings.sayHeartRate) stats.heartRate?.let { add("Heart rate, $it.") }
        if (settings.sayCalories) add("Calories, ${stats.calories.roundToInt()}.")
    }.joinToString(" ")

    fun started(type: ActivityType, goal: RunGoal): String {
        val what = when (type) {
            ActivityType.RUN -> "Run started."
            ActivityType.WALK -> "Walk started."
            ActivityType.CYCLE -> "Ride started."
        }
        return if (goal.isOpen) what else "$what Your goal is ${describe(goal)}."
    }

    fun paused() = "Paused."
    fun resumed() = "Resumed."
    fun autoPaused() = "Auto paused."
    fun signalLost() = "GPS signal lost. Still recording."
    fun signalRegained() = "GPS signal back."

    fun halfway(goal: RunGoal) = "Halfway to ${describe(goal)}. Keep going."

    fun goalReached(goal: RunGoal, stats: LiveStats): String = when (goal.type) {
        GoalType.DISTANCE -> "Goal reached. ${describe(goal)} in ${duration(stats.movingMs)}. Great work."
        GoalType.OPEN -> ""
        else -> "Goal reached. ${describe(goal)}, ${distance(stats.distanceM)} covered. Great work."
    }

    fun lap(index: Int, distanceM: Double, movingMs: Long) = "Lap $index. ${distance(distanceM)}, ${duration(movingMs)}."

    fun finished(stats: LiveStats): String = "Finished. ${distance(stats.distanceM)} in ${duration(stats.movingMs)}."

    private fun describe(goal: RunGoal): String = when (goal.type) {
        GoalType.OPEN -> "open"
        GoalType.DISTANCE -> distance(goal.value)
        GoalType.DURATION -> duration((goal.value * 1_000).toLong())
        GoalType.CALORIES -> "${goal.value.roundToInt()} calories"
    }

    fun distance(meters: Double): String {
        val hundredths = floor(unit.toUnits(meters) * 100 + 0.5).toLong()
        val number = if (hundredths % 100 == 0L) (hundredths / 100).toString() else String.format(Locale.US, "%.2f", hundredths / 100.0).trimEnd('0')
        return "$number ${if (number == "1") unit.spokenSingular else unit.spokenPlural}"
    }

    fun duration(ms: Long): String {
        val total = ms / 1_000
        val h = total / 3_600
        val m = total % 3_600 / 60
        val s = total % 60
        return buildList {
            if (h > 0) add(plural(h, "hour"))
            if (m > 0) add(plural(m, "minute"))
            if ((s > 0 && h == 0L) || isEmpty()) add(plural(s, "second"))
        }.joinToString(" ")
    }

    fun pace(secPerKm: Double): String {
        val total = (secPerKm * unit.metersPerUnit / 1_000).roundToInt().toLong()
        return "${duration(total * 1_000)} per ${unit.spokenSingular}"
    }

    private fun speed(mps: Double): String {
        val v = String.format(Locale.US, "%.1f", mps * 3_600 / unit.metersPerUnit)
        return "$v ${unit.spokenPlural} per hour"
    }

    private fun plural(n: Long, word: String) = if (n == 1L) "1 $word" else "$n ${word}s"
}
