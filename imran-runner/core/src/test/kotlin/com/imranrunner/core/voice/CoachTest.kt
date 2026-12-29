package com.imranrunner.core.voice

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.Split
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.tracking.Phase
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CoachTest {
    private fun stats(meters: Double, seconds: Int, phase: Phase = Phase.RECORDING) = LiveStats(
        phase = phase, distanceM = meters, movingMs = seconds * 1_000L,
        averagePaceSecPerKm = seconds / (meters / 1_000), averageSpeedMps = meters / seconds, calories = 212.4, heartRate = 151,
    )

    private fun dueAt(settings: CoachSettings, unit: UnitSystem, upTo: Int = 6_000): List<Int> {
        val s = CoachScheduler(settings, unit)
        return (0..upTo step 5).filter { s.isDue(stats(it + 0.01, 1 + it / 3)) }
    }

    @Test
    fun `speaks once for every kilometre`() {
        assertEquals(listOf(1_000, 2_000, 3_000, 4_000, 5_000, 6_000), dueAt(CoachSettings(), UnitSystem.METRIC))
        assertEquals(listOf(1_610, 3_220, 4_830), dueAt(CoachSettings(), UnitSystem.IMPERIAL))
        assertEquals(12, dueAt(CoachSettings(interval = CoachInterval.HALF_UNIT), UnitSystem.METRIC).size)
        assertEquals(1, dueAt(CoachSettings(interval = CoachInterval.FIVE_UNITS), UnitSystem.METRIC).size)
        assertTrue(dueAt(CoachSettings(enabled = false), UnitSystem.METRIC).isEmpty())
    }

    @Test
    fun `time intervals follow moving time and stay silent while paused`() {
        val s = CoachScheduler(CoachSettings(interval = CoachInterval.FIVE_MINUTES), UnitSystem.METRIC)
        assertFalse(s.isDue(stats(900.0, 299)))
        assertFalse(s.isDue(stats(900.0, 300, Phase.PAUSED)))
        assertTrue(s.isDue(stats(900.0, 300)))
        assertFalse(s.isDue(stats(901.0, 301)))
    }

    @Test
    fun `after a crash it does not repeat what was already said`() {
        val s = CoachScheduler(CoachSettings(), UnitSystem.METRIC, startDistanceM = 3_400.0)
        assertFalse(s.isDue(stats(3_500.0, 1_000)))
        assertTrue(s.isDue(stats(4_000.0, 1_200)))
    }

    @Test
    fun `sentences`() {
        val phrases = CoachPhrases(CoachSettings(saySplitPace = true, sayHeartRate = true, sayCalories = true), UnitSystem.METRIC)
        assertEquals(
            "Distance, 1 kilometre. Time, 5 minutes 30 seconds. Average pace, 5 minutes 30 seconds per kilometre. " +
                "Last kilometre, 5 minutes per kilometre. Heart rate, 151. Calories, 212.",
            phrases.progress(stats(1_000.0, 330), Split(1, 1_000.0, 300_000)),
        )
        assertEquals("1 hour 5 minutes", phrases.duration(3_912_000))
        assertEquals("0 seconds", phrases.duration(400))
        assertEquals("2.5 kilometres", phrases.distance(2_500.0))
        assertEquals("Run started. Your goal is 5 kilometres.", phrases.started(ActivityType.RUN, RunGoal(GoalType.DISTANCE, 5_000.0)))
        assertEquals("Ride started.", phrases.started(ActivityType.CYCLE, RunGoal.Open))
        assertEquals("Goal reached. 30 minutes, 5.21 kilometres covered. Great work.", phrases.goalReached(RunGoal(GoalType.DURATION, 1_800.0), stats(5_210.0, 1_800)))
        assertEquals("1 mile", CoachPhrases(CoachSettings(), UnitSystem.IMPERIAL).distance(1_609.344))
    }

    @Test
    fun `cycling hears speed instead of pace`() {
        val text = CoachPhrases(CoachSettings(), UnitSystem.METRIC).progress(stats(5_000.0, 600).copy(activity = ActivityType.CYCLE))
        assertEquals("Distance, 5 kilometres. Time, 10 minutes. Average speed, 30.0 kilometres per hour.", text)
    }

    @Test
    fun `settings summary`() {
        assertEquals("Distance, Pace, Time", CoachSettings().summary())
        assertEquals("Off", CoachSettings(enabled = false).summary())
        assertEquals("Every 1 mi", CoachInterval.ONE_UNIT.labelFor(UnitSystem.IMPERIAL))
    }
}
