package com.imranrunner.core.model

import kotlinx.serialization.Serializable

@Serializable
enum class GoalType(val label: String) {
    OPEN("Open goal"),
    DISTANCE("Distance goal"),
    DURATION("Duration goal"),
    CALORIES("Calorie goal"),
}

/**
 * What the runner wants from this activity.
 *
 * [value] is metres, seconds or kilocalories depending on [type]; it is ignored for [GoalType.OPEN].
 */
@Serializable
data class RunGoal(val type: GoalType = GoalType.OPEN, val value: Double = 0.0) {

    val isOpen: Boolean get() = type == GoalType.OPEN || value <= 0.0

    /** Completed share of the goal, 0..1. An open goal has no progress. */
    fun progress(distanceM: Double, movingMs: Long, calories: Double): Double {
        if (isOpen) return 0.0
        val done = when (type) {
            GoalType.OPEN -> return 0.0
            GoalType.DISTANCE -> distanceM
            GoalType.DURATION -> movingMs / 1_000.0
            GoalType.CALORIES -> calories
        }
        return (done / value).coerceIn(0.0, 1.0)
    }

    companion object {
        val Open = RunGoal()
    }
}
