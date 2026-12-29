package com.imranrunner.core.analysis

import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.EngineConfig
import com.imranrunner.core.tracking.EngineEvent
import com.imranrunner.core.tracking.GpsModel
import com.imranrunner.core.tracking.Route
import com.imranrunner.core.tracking.simulate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/** Builds a track from (metres, seconds) legs, one point every ten metres; a leg of 0 m is a rest. */
internal fun track(vararg legs: Pair<Double, Double>, heartRate: Int? = null, countRests: Boolean = false): List<TrackPoint> {
    val out = arrayListOf(TrackPoint(23.79, 90.40, 0, 0, 0.0, altitudeM = 10.0, heartRate = heartRate))
    var time = 0.0
    var moving = 0.0
    var distance = 0.0
    for ((meters, seconds) in legs) {
        if (meters == 0.0) {
            time += seconds
            if (countRests) moving += seconds
            continue
        }
        val n = (meters / 10).toInt()
        repeat(n) {
            time += seconds / n
            moving += seconds / n
            distance += meters / n
            out += TrackPoint(
                23.79 + distance / 110_700, 90.40, (time * 1_000).toLong(), (moving * 1_000).toLong(), distance,
                altitudeM = 10.0, speedMps = meters / seconds, heartRate = heartRate,
            )
        }
    }
    return out
}

class RunAnalysisTest {
    @Test
    fun `splits interpolate the exact boundary and keep the remainder`() {
        val points = track(1_000.0 to 300.0, 1_000.0 to 330.0, 505.0 to 151.5)
        val splits = RunAnalysis.splits(points, UnitSystem.METRIC)
        assertEquals(3, splits.size)
        assertEquals(300_000.0, splits[0].movingMs.toDouble(), 20.0)
        assertEquals(330_000.0, splits[1].movingMs.toDouble(), 20.0)
        assertTrue(splits[2].isPartial)
        assertEquals(505.0, splits[2].distanceM, 0.01)
        assertEquals(300.0, splits[2].paceSecPerKm, 1.0)
        assertEquals("splits add up to the run", points.last().movingMs, splits.sumOf { it.movingMs })
    }

    @Test
    fun `a few leftover metres are not a split`() {
        assertEquals(2, RunAnalysis.splits(track(2_010.0 to 600.0), UnitSystem.METRIC).size)
        assertEquals(1, RunAnalysis.splits(track(600.0 to 180.0), UnitSystem.METRIC).size)
        assertTrue(RunAnalysis.splits(emptyList(), UnitSystem.METRIC).isEmpty())
    }

    @Test
    fun `mile splits`() {
        val splits = RunAnalysis.splits(track(5_000.0 to 1_500.0), UnitSystem.IMPERIAL)
        assertEquals(listOf(false, false, false, true), splits.map { it.isPartial })
        assertEquals(482_803.0, splits[0].movingMs.toDouble(), 30.0)
    }

    @Test
    fun `heart rate and climb belong to the split they happened in`() {
        val a = track(1_000.0 to 300.0, heartRate = 140)
        val b = track(1_000.0 to 300.0, heartRate = 160).drop(1).mapIndexed { i, p ->
            p.copy(distanceM = p.distanceM + 1_000, movingMs = p.movingMs + 300_000, timeMs = p.timeMs + 300_000, altitudeM = 10.0 + i * 0.2)
        }
        val splits = RunAnalysis.splits(a + b, UnitSystem.METRIC)
        assertEquals(140, splits[0].averageHeartRate)
        assertEquals(160, splits[1].averageHeartRate)
        assertEquals(0.0, splits[0].elevationGainM, 0.01)
        assertEquals(20.0, splits[1].elevationGainM, 2.5)
    }

    @Test
    fun `best kilometre is found wherever it lies`() {
        // 5 min/km, then one kilometre at 4:00 starting off any round number, then 5 min/km again.
        val points = track(730.0 to 219.0, 1_000.0 to 240.0, 3_400.0 to 1_020.0)
        val best = RunAnalysis.bestEfforts(points)
        assertEquals(240_000.0, best.getValue(RecordDistance.ONE_KM).toDouble(), 50.0)
        assertEquals("the fast kilometre plus 4 km", 240_000.0 + 4_000 * 300.0, best.getValue(RecordDistance.FIVE_KM).toDouble(), 100.0)
        assertNull("not covered, no record", best[RecordDistance.TEN_KM])
    }

    @Test
    fun `resting counts against a best effort`() {
        val rested = RunAnalysis.bestEfforts(track(500.0 to 100.0, 0.0 to 60.0, 500.0 to 100.0))
        assertEquals(260_000.0, rested.getValue(RecordDistance.ONE_KM).toDouble(), 50.0)
    }

    @Test
    fun `the fast search agrees with trying every window`() {
        val points = simulate(Route.parkLoop(2_600.0, 3.2).stand(25).run(900.0, 3.9), GpsModel.SUBURB, 5)
            .events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point }
        val d = points.map { it.distanceM }
        val t = points.map { it.timeMs.toDouble() }
        fun timeAt(x: Double): Double {
            val i = d.indexOfLast { it <= x }
            if (i >= d.lastIndex) return t.last()
            return t[i] + (x - d[i]) / (d[i + 1] - d[i]).coerceAtLeast(1e-9) * (t[i + 1] - t[i])
        }
        for (target in listOf(RecordDistance.ONE_KM, RecordDistance.ONE_MILE)) {
            var brute = Double.MAX_VALUE
            var x = 0.0
            while (x + target.meters <= d.last()) {
                brute = minOf(brute, timeAt(x + target.meters) - timeAt(x))
                x += 0.5
            }
            val fast = RunAnalysis.bestEfforts(points).getValue(target).toDouble()
            assertEquals(brute, fast, 400.0)
            assertTrue("never slower than any window", fast <= brute + 1)
        }
    }

    @Test
    fun `summary splits match the ones announced during the run`() {
        for (unit in UnitSystem.entries) {
            val r = simulate(Route.parkLoop(4_300.0, 3.1), GpsModel.OPEN_SKY, 9, EngineConfig(unit = unit))
            val points = r.events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point }
            val later = RunAnalysis.splits(points, unit).filterNot { it.isPartial }
            assertEquals(r.stats.splits.size, later.size)
            r.stats.splits.zip(later).forEach { (live, saved) ->
                assertTrue("live ${live.movingMs} saved ${saved.movingMs}", abs(live.movingMs - saved.movingMs) <= 1_500)
            }
        }
    }

    @Test
    fun `graph series cover the run without spikes`() {
        val points = simulate(Route.parkLoop(5_000.0, 3.0), GpsModel.CITY, 2).events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point }
        val series = RunAnalysis.series(points)
        assertTrue("${series.size}", series.size in 80..125)
        assertTrue("${series.minOf { it.speedMps }}..${series.maxOf { it.speedMps }}", series.all { it.speedMps in 2.0..4.2 })
        assertTrue(series.zipWithNext().all { (a, b) -> b.distanceM > a.distanceM })
        assertTrue("too short to draw", RunAnalysis.series(points.take(3)).isEmpty())
    }

    @Test
    fun `heart rate zones`() {
        assertEquals(HeartRateZone.AEROBIC, HeartRateZone.of(140, 187))
        assertEquals(HeartRateZone.MAXIMUM, HeartRateZone.of(200, 187))
        assertNull(HeartRateZone.of(60, 187))
        val zones = HeartRateZone.distribution(track(1_000.0 to 300.0, heartRate = 140), 187)
        assertEquals(mapOf(HeartRateZone.AEROBIC to 300_000L), zones)
    }
}
