package com.imranrunner.core.analysis

import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.Split
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.model.UnitSystem
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** One step of the pace, speed, elevation and heart-rate graphs. */
data class SeriesPoint(
    val distanceM: Double,
    val movingMs: Long,
    val speedMps: Double,
    val altitudeM: Double?,
    val heartRate: Int?,
)

/** Everything the summary screen derives from the recorded points of one activity. */
object RunAnalysis {
    /** A trailing remainder shorter than this is noise, not a split. */
    private const val MIN_PARTIAL_SPLIT_M = 20.0

    fun splits(points: List<TrackPoint>, unit: UnitSystem): List<Split> {
        if (points.size < 2) return emptyList()
        val length = unit.metersPerUnit
        val out = ArrayList<Split>()
        var startMoving = points.first().movingMs
        val origin = points.first().distanceM
        var climb = Climb()
        var heart = 0.0
        var heartMs = 0L

        fun close(distance: Double, movingAt: Long, partial: Boolean) {
            out += Split(
                index = out.size + 1,
                distanceM = distance,
                movingMs = movingAt - startMoving,
                elevationGainM = climb.gain,
                averageHeartRate = if (heartMs > 0) (heart / heartMs).roundToInt() else null,
                isPartial = partial,
            )
            startMoving = movingAt
            climb = climb.next()
            heart = 0.0
            heartMs = 0
        }

        for (i in 1 until points.size) {
            val a = points[i - 1]
            val b = points[i]
            climb.add(b.altitudeM)
            val dt = b.movingMs - a.movingMs
            if (b.heartRate != null && dt > 0) {
                heart += b.heartRate.toDouble() * dt
                heartMs += dt
            }
            while (b.distanceM - origin >= (out.size + 1) * length && b.distanceM > a.distanceM) {
                val boundary = origin + (out.size + 1) * length
                val f = ((boundary - a.distanceM) / (b.distanceM - a.distanceM)).coerceIn(0.0, 1.0)
                close(length, a.movingMs + (f * dt).toLong(), partial = false)
            }
        }
        val rest = points.last().distanceM - origin - out.size * length
        if (rest >= MIN_PARTIAL_SPLIT_M) close(rest, points.last().movingMs, partial = true)
        return out
    }

    /** Counts climb only once it exceeds the leftover noise of the stored altitude. */
    private class Climb(private var reference: Double = Double.NaN) {
        var gain = 0.0
            private set

        fun add(altitude: Double?) {
            if (altitude == null) return
            when {
                reference.isNaN() -> reference = altitude
                altitude - reference >= 2.0 -> {
                    gain += altitude - reference
                    reference = altitude
                }
                reference - altitude >= 2.0 -> reference = altitude
            }
        }

        fun next() = Climb(reference)
    }

    /**
     * The fastest time over every standard distance the activity covers, in milliseconds.
     *
     * Real elapsed time is used, so a rest in the middle counts against the time, as it would in a race.
     */
    fun bestEfforts(points: List<TrackPoint>): Map<RecordDistance, Long> {
        if (points.size < 2) return emptyMap()
        val d = DoubleArray(points.size) { points[it].distanceM }
        val t = LongArray(points.size) { points[it].timeMs }
        val out = LinkedHashMap<RecordDistance, Long>()
        for (target in RecordDistance.entries) {
            if (d.last() - d.first() < target.meters) continue
            out[target] = fastest(d, t, target.meters)
        }
        return out
    }

    /** Distance over time is piecewise linear, so the optimum starts or ends exactly on a point. */
    private fun fastest(d: DoubleArray, t: LongArray, length: Double): Long {
        var best = Double.MAX_VALUE
        var from = 0
        for (end in d.indices) {
            val start = d[end] - length
            if (start < d[0]) continue
            while (from + 1 < d.size && d[from + 1] <= start) from++
            best = min(best, t[end] - timeAt(d, t, from, start))
        }
        var to = 0
        for (start in d.indices) {
            val end = d[start] + length
            if (end > d.last()) break
            while (to + 1 < d.size && d[to + 1] < end) to++
            best = min(best, timeAt(d, t, to, end) - t[start])
        }
        return best.toLong()
    }

    private fun timeAt(d: DoubleArray, t: LongArray, i: Int, distance: Double): Double {
        if (i + 1 >= d.size) return t.last().toDouble()
        val span = d[i + 1] - d[i]
        if (span <= 0) return t[i].toDouble()
        return t[i] + (distance - d[i]) / span * (t[i + 1] - t[i])
    }

    /** Resamples to at most [buckets] evenly spaced steps, averaging within each one. */
    fun series(points: List<TrackPoint>, buckets: Int = 120): List<SeriesPoint> {
        if (points.size < 3) return emptyList()
        val total = points.last().distanceM - points.first().distanceM
        if (total < 30) return emptyList()
        val step = max(total / buckets, 10.0)
        val raw = ArrayList<SeriesPoint>()
        var start = points.first()
        var altitude = 0.0
        var altitudes = 0
        var heart = 0
        var hearts = 0
        for (p in points) {
            p.altitudeM?.let { altitude += it; altitudes++ }
            p.heartRate?.let { heart += it; hearts++ }
            val distance = p.distanceM - start.distanceM
            val time = p.movingMs - start.movingMs
            if (distance >= step && time > 0) {
                raw += SeriesPoint(
                    distanceM = p.distanceM,
                    movingMs = p.movingMs,
                    speedMps = distance / (time / 1_000.0),
                    altitudeM = if (altitudes > 0) altitude / altitudes else null,
                    heartRate = if (hearts > 0) heart / hearts else null,
                )
                start = p
                altitude = 0.0
                altitudes = 0
                heart = 0
                hearts = 0
            }
        }
        return raw.mapIndexed { i, p ->
            val near = raw.subList(max(0, i - 1), min(raw.size, i + 2))
            p.copy(speedMps = near.map { it.speedMps }.average())
        }
    }
}

/** Training zones as shares of maximum heart rate. */
enum class HeartRateZone(val label: String, val fromShare: Double, val toShare: Double) {
    WARM_UP("Warm up", 0.50, 0.60),
    EASY("Easy", 0.60, 0.70),
    AEROBIC("Aerobic", 0.70, 0.80),
    THRESHOLD("Threshold", 0.80, 0.90),
    MAXIMUM("Maximum", 0.90, 1.01),
    ;

    companion object {
        fun of(bpm: Int, maxHeartRate: Int): HeartRateZone? {
            val share = bpm.toDouble() / maxHeartRate
            return if (share < WARM_UP.fromShare) null else entries.firstOrNull { share < it.toShare } ?: MAXIMUM
        }

        /** Moving time spent in each zone, in milliseconds. */
        fun distribution(points: List<TrackPoint>, maxHeartRate: Int): Map<HeartRateZone, Long> {
            val out = LinkedHashMap<HeartRateZone, Long>()
            points.zipWithNext { a, b ->
                val zone = b.heartRate?.let { of(it, maxHeartRate) }
                val dt = b.movingMs - a.movingMs
                if (zone != null && dt in 1..30_000) out[zone] = (out[zone] ?: 0) + dt
            }
            return out
        }
    }
}
