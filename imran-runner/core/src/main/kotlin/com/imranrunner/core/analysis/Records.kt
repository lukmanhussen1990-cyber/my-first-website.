package com.imranrunner.core.analysis

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.RunRecord

/** A personal best and the run it came from. */
data class RecordEntry(val runId: Long, val value: Double, val achievedAtMs: Long)

sealed interface RecordKind {
    val label: String

    data class Fastest(val distance: RecordDistance) : RecordKind {
        override val label get() = "Fastest ${distance.label}"
    }

    data object LongestDistance : RecordKind { override val label = "Longest run" }
    data object LongestDuration : RecordKind { override val label = "Longest time" }
    data object MostElevation : RecordKind { override val label = "Most climbing" }
}

/** [previous] is null the first time something is achieved at all. */
data class RecordImprovement(val kind: RecordKind, val value: Double, val previous: Double?)

data class PersonalBests(
    /** Values are milliseconds. */
    val fastest: Map<RecordDistance, RecordEntry> = emptyMap(),
    val longestDistance: RecordEntry? = null,
    val longestDuration: RecordEntry? = null,
    val mostElevation: RecordEntry? = null,
) {
    val isEmpty: Boolean get() = longestDistance == null && fastest.isEmpty()

    companion object {
        /** Only runs set running records; a bike ride would beat every one of them. */
        fun of(records: List<RunRecord>): PersonalBests = records
            .filter { it.type == ActivityType.RUN }
            .sortedBy { it.startedAtMs }
            .fold(PersonalBests()) { bests, run -> bests.with(run) }
    }

    fun with(run: RunRecord): PersonalBests {
        fun entry(v: Double) = RecordEntry(run.id, v, run.startedAtMs)
        fun higher(old: RecordEntry?, v: Double, floor: Double) = if (v >= floor && (old == null || v > old.value)) entry(v) else old
        val merged = LinkedHashMap(fastest)
        for ((distance, ms) in run.bestEfforts) {
            val old = merged[distance]
            if (ms > 0 && (old == null || ms < old.value)) merged[distance] = entry(ms.toDouble())
        }
        return PersonalBests(
            fastest = RecordDistance.entries.filter { it in merged }.associateWith { merged.getValue(it) },
            longestDistance = higher(longestDistance, run.distanceM, 100.0),
            longestDuration = higher(longestDuration, run.movingMs.toDouble(), 60_000.0),
            mostElevation = higher(mostElevation, run.elevationGainM, 10.0),
        )
    }

    /** What [run] adds on top of these bests. */
    fun improvementsBy(run: RunRecord): List<RecordImprovement> {
        if (run.type != ActivityType.RUN) return emptyList()
        val after = with(run)
        val out = ArrayList<RecordImprovement>()
        for ((distance, entry) in after.fastest) {
            if (entry.runId == run.id && fastest[distance] != entry) out += RecordImprovement(RecordKind.Fastest(distance), entry.value, fastest[distance]?.value)
        }
        fun compare(kind: RecordKind, old: RecordEntry?, new: RecordEntry?) {
            if (new != null && new != old) out += RecordImprovement(kind, new.value, old?.value)
        }
        compare(RecordKind.LongestDistance, longestDistance, after.longestDistance)
        compare(RecordKind.LongestDuration, longestDuration, after.longestDuration)
        compare(RecordKind.MostElevation, mostElevation, after.mostElevation)
        return out
    }
}
