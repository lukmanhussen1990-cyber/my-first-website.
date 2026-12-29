package com.imranrunner.core.analysis

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.RunRecord
import java.time.LocalDate

enum class AchievementGroup(val label: String) { MILESTONES("Milestones"), LIFETIME("Lifetime"), CONSISTENCY("Consistency"), SPEED("Speed"), SPECIAL("Special") }

enum class Achievement(
    /** Stored in the database; never change one that has shipped. */
    val key: String,
    val title: String,
    val description: String,
    val group: AchievementGroup,
    /** Short text on the badge itself. */
    val badge: String,
) {
    FIRST_RUN("first_run", "First Run", "Finish your first run", AchievementGroup.MILESTONES, "1ST"),
    FIRST_1K("first_1k", "First 1 KM", "Run 1 km in one go", AchievementGroup.MILESTONES, "1K"),
    FIRST_5K("first_5k", "First 5 KM", "Run 5 km in one go", AchievementGroup.MILESTONES, "5K"),
    FIRST_10K("first_10k", "First 10 KM", "Run 10 km in one go", AchievementGroup.MILESTONES, "10K"),
    HALF_MARATHON("half_marathon", "Half Marathon", "Run 21.1 km in one go", AchievementGroup.MILESTONES, "21K"),
    MARATHON("marathon", "Marathon", "Run 42.2 km in one go", AchievementGroup.MILESTONES, "42K"),

    LIFETIME_50K("lifetime_50k", "50 KM Lifetime", "Run 50 km in total", AchievementGroup.LIFETIME, "50"),
    LIFETIME_100K("lifetime_100k", "100 KM Lifetime", "Run 100 km in total", AchievementGroup.LIFETIME, "100"),
    LIFETIME_250K("lifetime_250k", "250 KM Lifetime", "Run 250 km in total", AchievementGroup.LIFETIME, "250"),
    LIFETIME_500K("lifetime_500k", "500 KM Lifetime", "Run 500 km in total", AchievementGroup.LIFETIME, "500"),
    LIFETIME_1000K("lifetime_1000k", "1000 KM Lifetime", "Run 1000 km in total", AchievementGroup.LIFETIME, "1000"),

    STREAK_3("streak_3", "Three-Day Streak", "Run three days in a row", AchievementGroup.CONSISTENCY, "3D"),
    STREAK_7("streak_7", "Seven-Day Streak", "Run seven days in a row", AchievementGroup.CONSISTENCY, "7D"),
    STREAK_30("streak_30", "Thirty-Day Streak", "Run thirty days in a row", AchievementGroup.CONSISTENCY, "30D"),
    RUNS_10("runs_10", "Ten Runs", "Finish ten runs", AchievementGroup.CONSISTENCY, "×10"),
    RUNS_50("runs_50", "Fifty Runs", "Finish fifty runs", AchievementGroup.CONSISTENCY, "×50"),

    FASTEST_KM("fastest_km", "Fastest Kilometre", "Beat your own best kilometre", AchievementGroup.SPEED, "FAST"),
    PERSONAL_BEST("personal_best", "New Personal Best", "Beat any of your personal bests", AchievementGroup.SPEED, "PB"),
    SUB_25_5K("sub_25_5k", "Sub-25 5 KM", "Run 5 km in under 25 minutes", AchievementGroup.SPEED, "<25"),

    EARLY_BIRD("early_bird", "Early Bird", "Start a run before 6 AM", AchievementGroup.SPECIAL, "AM"),
    NIGHT_OWL("night_owl", "Night Owl", "Start a run after 9 PM", AchievementGroup.SPECIAL, "PM"),
    HOUR_OF_POWER("hour_of_power", "Hour of Power", "Keep running for a full hour", AchievementGroup.SPECIAL, "60′"),
    CLIMBER("climber", "Climber", "Climb 100 m in one run", AchievementGroup.SPECIAL, "▲"),
    ;

    companion object {
        fun fromKey(key: String): Achievement? = entries.firstOrNull { it.key == key }
    }
}

data class AchievementState(
    val achievement: Achievement,
    /** When it was first earned, or null while locked. */
    val unlockedAtMs: Long? = null,
    val runId: Long? = null,
    /** How often it was earned; only record-breaking badges can go above one. */
    val timesEarned: Int = 0,
    /** 0..1 towards unlocking. */
    val progress: Double = 0.0,
) {
    val isUnlocked: Boolean get() = unlockedAtMs != null
}

/**
 * Replays the whole history in order. Nothing is ever granted by hand, so deleting a run also takes
 * back what only that run had earned.
 */
object AchievementEvaluator {
    fun evaluate(records: List<RunRecord>): List<AchievementState> {
        val runs = records.filter { it.type == ActivityType.RUN }.sortedBy { it.startedAtMs }
        val earned = HashMap<Achievement, AchievementState>()
        fun earn(a: Achievement, run: RunRecord) {
            val old = earned[a]
            earned[a] = if (old == null) AchievementState(a, run.startedAtMs + run.elapsedMs, run.id, 1, 1.0) else old.copy(timesEarned = old.timesEarned + 1)
        }
        fun earnOnce(a: Achievement, run: RunRecord) { if (a !in earned) earn(a, run) }

        var lifetime = 0.0
        var longest = 0.0
        var longestMs = 0L
        var climb = 0.0
        var streak = 0
        var bestStreak = 0
        var lastDay: LocalDate? = null
        var bests = PersonalBests()
        runs.forEachIndexed { index, run ->
            earnOnce(Achievement.FIRST_RUN, run)
            milestones.forEach { (a, meters) -> if (run.distanceM >= meters) earnOnce(a, run) }

            lifetime += run.distanceM
            totals.forEach { (a, meters) -> if (lifetime >= meters) earnOnce(a, run) }
            counts.forEach { (a, n) -> if (index + 1 >= n) earnOnce(a, run) }

            val day = run.localDate
            val before = lastDay
            streak = when {
                before == null -> 1
                day == before -> streak
                day == before.plusDays(1) -> streak + 1
                else -> 1
            }
            lastDay = day
            bestStreak = maxOf(bestStreak, streak)
            streaks.forEach { (a, n) -> if (streak >= n) earnOnce(a, run) }

            val beaten = bests.improvementsBy(run).filter { it.previous != null }
            if (beaten.any { it.kind == RecordKind.Fastest(RecordDistance.ONE_KM) }) earn(Achievement.FASTEST_KM, run)
            if (beaten.isNotEmpty()) earn(Achievement.PERSONAL_BEST, run)
            bests = bests.with(run)

            if ((run.bestEfforts[RecordDistance.FIVE_KM] ?: Long.MAX_VALUE) < 25 * 60_000L) earnOnce(Achievement.SUB_25_5K, run)
            if (run.startedAt.hour in 3..5) earnOnce(Achievement.EARLY_BIRD, run)
            if (run.startedAt.hour >= 21) earnOnce(Achievement.NIGHT_OWL, run)
            if (run.movingMs >= 3_600_000) earnOnce(Achievement.HOUR_OF_POWER, run)
            if (run.elevationGainM >= 100) earnOnce(Achievement.CLIMBER, run)
            longest = maxOf(longest, run.distanceM)
            longestMs = maxOf(longestMs, run.movingMs)
            climb = maxOf(climb, run.elevationGainM)
        }

        return Achievement.entries.map { a ->
            earned[a] ?: AchievementState(
                a,
                progress = when (a) {
                    in milestones -> longest / milestones.getValue(a)
                    in totals -> lifetime / totals.getValue(a)
                    in counts -> runs.size.toDouble() / counts.getValue(a)
                    in streaks -> bestStreak.toDouble() / streaks.getValue(a)
                    Achievement.HOUR_OF_POWER -> longestMs / 3_600_000.0
                    Achievement.CLIMBER -> climb / 100.0
                    else -> 0.0
                }.coerceIn(0.0, 0.99),
            )
        }
    }

    private val milestones = mapOf(
        Achievement.FIRST_1K to 1_000.0,
        Achievement.FIRST_5K to 5_000.0,
        Achievement.FIRST_10K to 10_000.0,
        Achievement.HALF_MARATHON to RecordDistance.HALF_MARATHON.meters,
        Achievement.MARATHON to RecordDistance.MARATHON.meters,
    )
    private val totals = mapOf(
        Achievement.LIFETIME_50K to 50_000.0,
        Achievement.LIFETIME_100K to 100_000.0,
        Achievement.LIFETIME_250K to 250_000.0,
        Achievement.LIFETIME_500K to 500_000.0,
        Achievement.LIFETIME_1000K to 1_000_000.0,
    )
    private val counts = mapOf(Achievement.RUNS_10 to 10, Achievement.RUNS_50 to 50)
    private val streaks = mapOf(Achievement.STREAK_3 to 3, Achievement.STREAK_7 to 7, Achievement.STREAK_30 to 30)
}
