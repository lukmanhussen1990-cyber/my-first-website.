package com.imranrunner.core.analysis

import com.imranrunner.core.model.RunRecord
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.YearMonth
import java.time.temporal.TemporalAdjusters

data class PeriodSummary(
    val count: Int = 0,
    val distanceM: Double = 0.0,
    val movingMs: Long = 0,
    val calories: Double = 0.0,
    val elevationGainM: Double = 0.0,
) {
    /** Total time over total distance, so a long slow run weighs more than a short fast one. */
    val paceSecPerKm: Double? get() = if (distanceM >= 10) movingMs / distanceM else null
    val averageSpeedMps: Double get() = if (movingMs > 0) distanceM / (movingMs / 1_000.0) else 0.0

    companion object {
        fun of(records: Iterable<RunRecord>): PeriodSummary = records.fold(PeriodSummary()) { s, r ->
            PeriodSummary(
                s.count + 1,
                s.distanceM + r.distanceM,
                s.movingMs + r.movingMs,
                s.calories + r.calories,
                s.elevationGainM + r.elevationGainM,
            )
        }
    }
}

/** A total and the bars that make it up. */
data class PeriodStats(val summary: PeriodSummary, val barsM: List<Double>)

/** Calendar maths over saved activities. Weeks run Monday to Sunday. */
object Statistics {
    fun weekStart(date: LocalDate): LocalDate = date.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))

    /** Seven bars, Monday first. */
    fun week(records: List<RunRecord>, anyDay: LocalDate): PeriodStats {
        val start = weekStart(anyDay)
        val inside = records.filter { it.localDate >= start && it.localDate < start.plusDays(7) }
        val bars = DoubleArray(7)
        inside.forEach { bars[it.localDate.dayOfWeek.value - 1] += it.distanceM }
        return PeriodStats(PeriodSummary.of(inside), bars.toList())
    }

    /** One bar per day of the month. */
    fun month(records: List<RunRecord>, month: YearMonth): PeriodStats {
        val inside = records.filter { YearMonth.from(it.localDate) == month }
        val bars = DoubleArray(month.lengthOfMonth())
        inside.forEach { bars[it.localDate.dayOfMonth - 1] += it.distanceM }
        return PeriodStats(PeriodSummary.of(inside), bars.toList())
    }

    /** Twelve bars, January first. */
    fun year(records: List<RunRecord>, year: Int): PeriodStats {
        val inside = records.filter { it.localDate.year == year }
        val bars = DoubleArray(12)
        inside.forEach { bars[it.localDate.monthValue - 1] += it.distanceM }
        return PeriodStats(PeriodSummary.of(inside), bars.toList())
    }

    /** Days in a row with an activity, ending today or yesterday; today still has time to count. */
    fun currentStreak(records: List<RunRecord>, today: LocalDate): Int {
        val days = records.mapTo(HashSet()) { it.localDate }
        var day = if (today in days) today else today.minusDays(1)
        var streak = 0
        while (day in days) {
            streak++
            day = day.minusDays(1)
        }
        return streak
    }

    fun longestStreak(records: List<RunRecord>): Int {
        var best = 0
        var current = 0
        var previous: LocalDate? = null
        for (day in records.map { it.localDate }.distinct().sorted()) {
            current = if (previous?.plusDays(1) == day) current + 1 else 1
            best = maxOf(best, current)
            previous = day
        }
        return best
    }
}
