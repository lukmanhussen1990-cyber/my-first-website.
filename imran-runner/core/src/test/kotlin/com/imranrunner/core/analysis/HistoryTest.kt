package com.imranrunner.core.analysis

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.RunRecord
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.YearMonth
import java.time.ZoneOffset

private var nextId = 1L

private fun run(
    date: String, km: Double, minutes: Double, type: ActivityType = ActivityType.RUN, time: String = "07:30", offsetHours: Int = 6,
    best: Map<RecordDistance, Long> = emptyMap(), climb: Double = 0.0,
): RunRecord {
    val offset = ZoneOffset.ofHours(offsetHours)
    return RunRecord(
        id = nextId++, type = type, startedAtMs = LocalDateTime.parse("${date}T$time").toInstant(offset).toEpochMilli(),
        zoneOffsetSeconds = offset.totalSeconds, distanceM = km * 1_000, movingMs = (minutes * 60_000).toLong(), bestEfforts = best, elevationGainM = climb,
    )
}

class StatisticsTest {
    // Monday 16 December 2024.
    private val runs = listOf(
        run("2024-12-15", 4.0, 20.0), // Sunday of the week before
        run("2024-12-16", 3.2, 16.0),
        run("2024-12-18", 5.0, 25.0),
        run("2024-12-18", 1.0, 6.0, time = "19:00"),
        run("2024-12-22", 10.0, 55.0, time = "23:50"),
        run("2024-12-23", 7.0, 35.0),
        run("2023-12-18", 9.0, 45.0),
    )

    @Test
    fun `a week runs Monday to Sunday`() {
        for (day in listOf("2024-12-16", "2024-12-19", "2024-12-22")) {
            val week = Statistics.week(runs, LocalDate.parse(day))
            assertEquals(4, week.summary.count)
            assertEquals(19_200.0, week.summary.distanceM, 0.001)
            assertEquals(listOf(3_200.0, 0.0, 6_000.0, 0.0, 0.0, 0.0, 10_000.0), week.barsM)
        }
        assertEquals(LocalDate.parse("2024-12-30"), Statistics.weekStart(LocalDate.parse("2025-01-02")))
    }

    @Test
    fun `month and year totals`() {
        val month = Statistics.month(runs, YearMonth.of(2024, 12))
        assertEquals(6, month.summary.count)
        assertEquals(31, month.barsM.size)
        assertEquals(6_000.0, month.barsM[17], 0.001)
        // Total time over total distance, not the mean of the paces.
        assertEquals(157.0 * 60 / 30.2, month.summary.paceSecPerKm!!, 0.01)
        val year = Statistics.year(runs, 2023)
        assertEquals(1, year.summary.count)
        assertEquals(9_000.0, year.barsM[11], 0.001)
        assertNull(Statistics.month(runs, YearMonth.of(2024, 11)).summary.paceSecPerKm)
    }

    @Test
    fun `a run keeps its local day wherever the phone is now`() {
        assertEquals(LocalDate.parse("2024-12-22"), run("2024-12-22", 1.0, 5.0, time = "23:50", offsetHours = 13).localDate)
        assertEquals(LocalDate.parse("2024-12-22"), run("2024-12-22", 1.0, 5.0, time = "00:10", offsetHours = -10).localDate)
    }

    @Test
    fun `streaks`() {
        val days = listOf("2024-02-27", "2024-02-28", "2024-02-29", "2024-03-01", "2024-03-01", "2024-03-05").map { run(it, 2.0, 12.0) }
        assertEquals(4, Statistics.longestStreak(days))
        assertEquals("today still has time", 1, Statistics.currentStreak(days, LocalDate.parse("2024-03-06")))
        assertEquals(1, Statistics.currentStreak(days, LocalDate.parse("2024-03-05")))
        assertEquals(0, Statistics.currentStreak(days, LocalDate.parse("2024-03-07")))
        assertEquals(4, Statistics.currentStreak(days, LocalDate.parse("2024-03-02")))
        assertEquals(0, Statistics.longestStreak(emptyList()))
    }
}

class RecordsTest {
    private val first = run("2024-01-01", 5.2, 27.0, best = mapOf(RecordDistance.ONE_KM to 300_000L, RecordDistance.FIVE_KM to 1_560_000L))
    private val slower = run("2024-01-03", 6.0, 33.0, best = mapOf(RecordDistance.ONE_KM to 310_000L, RecordDistance.FIVE_KM to 1_600_000L))
    private val faster = run("2024-01-05", 3.0, 14.0, best = mapOf(RecordDistance.ONE_KM to 280_000L))
    private val ride = run("2024-01-06", 40.0, 90.0, ActivityType.CYCLE, best = mapOf(RecordDistance.ONE_KM to 90_000L))

    @Test
    fun `bests come from runs only and in any order`() {
        for (order in listOf(listOf(first, slower, faster, ride), listOf(ride, faster, slower, first))) {
            val bests = PersonalBests.of(order)
            assertEquals(280_000.0, bests.fastest.getValue(RecordDistance.ONE_KM).value, 0.0)
            assertEquals(faster.id, bests.fastest.getValue(RecordDistance.ONE_KM).runId)
            assertEquals(first.id, bests.fastest.getValue(RecordDistance.FIVE_KM).runId)
            assertEquals(6_000.0, bests.longestDistance!!.value, 0.0)
        }
    }

    @Test
    fun `an improvement knows what it beat`() {
        val before = PersonalBests.of(listOf(first, slower))
        val better = before.improvementsBy(faster)
        assertEquals(listOf(RecordImprovement(RecordKind.Fastest(RecordDistance.ONE_KM), 280_000.0, 300_000.0)), better)
        assertTrue(before.improvementsBy(ride).isEmpty())
        assertTrue("equal is not better", before.improvementsBy(slower.copy(id = 99)).isEmpty())
        assertTrue("a first run beats nothing", PersonalBests().improvementsBy(first).all { it.previous == null })
    }

    @Test
    fun `deleting the record run gives the record back`() {
        val bests = PersonalBests.of(listOf(first, slower))
        assertEquals(300_000.0, bests.fastest.getValue(RecordDistance.ONE_KM).value, 0.0)
        assertTrue(PersonalBests.of(emptyList()).isEmpty)
    }
}

class AchievementsTest {
    private fun state(runs: List<RunRecord>, a: Achievement) = AchievementEvaluator.evaluate(runs).first { it.achievement == a }

    @Test
    fun `nothing is unlocked without runs`() {
        val all = AchievementEvaluator.evaluate(emptyList())
        assertEquals(Achievement.entries, all.map { it.achievement })
        assertTrue(all.none { it.isUnlocked } && all.all { it.progress == 0.0 })
        assertFalse("a walk is not a run", state(listOf(run("2024-01-01", 6.0, 60.0, ActivityType.WALK)), Achievement.FIRST_RUN).isUnlocked)
    }

    @Test
    fun `distance milestones need one single run`() {
        val twice = listOf(run("2024-01-01", 3.0, 18.0), run("2024-01-03", 3.0, 18.0))
        assertTrue(state(twice, Achievement.FIRST_1K).isUnlocked)
        assertFalse(state(twice, Achievement.FIRST_5K).isUnlocked)
        assertEquals(0.6, state(twice, Achievement.FIRST_5K).progress, 1e-9)
        val marathon = listOf(run("2024-01-01", 42.2, 250.0))
        for (a in listOf(Achievement.FIRST_5K, Achievement.FIRST_10K, Achievement.HALF_MARATHON, Achievement.MARATHON, Achievement.HOUR_OF_POWER)) assertTrue(state(marathon, a).isUnlocked)
        assertFalse("42.19 km is not a marathon", state(listOf(run("2024-01-01", 42.19, 250.0)), Achievement.MARATHON).isUnlocked)
    }

    @Test
    fun `lifetime distance unlocks on the run that crosses the line`() {
        val runs = (1..12).map { run("2024-01-%02d".format(it * 2), 9.0, 50.0) }
        val hundred = state(runs, Achievement.LIFETIME_100K)
        assertEquals(runs[11].id, hundred.runId)
        assertEquals(runs[11].startedAtMs + runs[11].elapsedMs, hundred.unlockedAtMs)
        assertEquals(108.0 / 250, state(runs, Achievement.LIFETIME_250K).progress, 1e-9)
        assertFalse("deleting a run takes it back", state(runs.dropLast(1), Achievement.LIFETIME_100K).isUnlocked)
    }

    @Test
    fun `seven days in a row`() {
        val week = (1..7).map { run("2024-01-%02d".format(it), 2.0, 12.0) }
        assertTrue(state(week, Achievement.STREAK_7).isUnlocked)
        assertEquals(week[6].id, state(week, Achievement.STREAK_7).runId)
        val gap = week.filterIndexed { i, _ -> i != 3 }
        assertFalse(state(gap, Achievement.STREAK_7).isUnlocked)
        assertEquals(3.0 / 7, state(gap, Achievement.STREAK_7).progress, 1e-9)
    }

    @Test
    fun `record badges count every time a record falls`() {
        fun km(day: Int, seconds: Int) = run("2024-01-%02d".format(day), 1.5, 9.0, best = mapOf(RecordDistance.ONE_KM to seconds * 1_000L))
        assertFalse("the first kilometre beats nobody", state(listOf(km(1, 320)), Achievement.FASTEST_KM).isUnlocked)
        val runs = listOf(km(1, 320), km(2, 330), km(3, 310), km(4, 300))
        assertEquals(2, state(runs, Achievement.FASTEST_KM).timesEarned)
        assertEquals(runs[2].id, state(runs, Achievement.FASTEST_KM).runId)
    }

    @Test
    fun `time of day uses the runner's own clock`() {
        assertTrue(state(listOf(run("2024-01-01", 2.0, 12.0, time = "05:30")), Achievement.EARLY_BIRD).isUnlocked)
        assertFalse(state(listOf(run("2024-01-01", 2.0, 12.0, time = "06:00")), Achievement.EARLY_BIRD).isUnlocked)
        assertTrue(state(listOf(run("2024-01-01", 2.0, 12.0, time = "21:15")), Achievement.NIGHT_OWL).isUnlocked)
    }

    @Test
    fun `keys are unique because they are stored`() {
        assertEquals(Achievement.entries.size, Achievement.entries.map { it.key }.toSet().size)
        assertEquals(Achievement.MARATHON, Achievement.fromKey("marathon"))
        assertNull(Achievement.fromKey("gone"))
    }
}
