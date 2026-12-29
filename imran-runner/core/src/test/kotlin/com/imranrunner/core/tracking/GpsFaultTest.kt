package com.imranrunner.core.tracking

import com.imranrunner.core.geo.Geodesy
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.LocationSample
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/** What happens when GPS misbehaves. */
class GpsFaultTest {
    private fun LocationSample.moved(eastM: Double, northM: Double) = copy(
        latitude = latitude + northM / Geodesy.metersPerDegreeLatitude(latitude),
        longitude = longitude + eastM / Geodesy.metersPerDegreeLongitude(latitude),
    )

    private fun List<EngineEvent>.points() = filterIsInstance<EngineEvent.PointRecorded>().map { it.point }

    @Test
    fun `single wild jumps are ignored`() {
        for (seed in 1L..10L) {
            val r = simulate(Route.straight(3_000.0, 3.2), GpsModel.SUBURB, seed) { t, s ->
                if (t.second > 30 && t.second % 60 == 0) s.moved(180.0, -140.0) else s
            }
            assertTrue("seed $seed: ${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) < 1.5)
            assertTrue("no jump reaches the map", r.events.points().zipWithNext().all { (a, b) ->
                a.segment != b.segment || Geodesy.distance(a.latitude, a.longitude, b.latitude, b.longitude) < 40
            })
        }
    }

    @Test
    fun `reflections off buildings that last a few seconds are ridden out`() {
        for (seed in 1L..10L) {
            val r = simulate(Route.straight(3_000.0, 3.2), GpsModel.SUBURB, seed) { t, s ->
                if (t.second > 30 && t.second % 120 < 4) s.moved(60.0, 45.0) else s
            }
            assertTrue("seed $seed: ${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) < 2.5)
        }
    }

    @Test
    fun `a jump to another city is never counted`() {
        val r = simulate(Route.straight(2_000.0, 3.0), GpsModel.OPEN_SKY, 2) { t, s ->
            if (t.second in 200..203) s.copy(latitude = 51.5, longitude = -0.12) else s
        }
        assertTrue("${r.stats.distanceM}", abs(r.stats.distanceM - 2_000) < 40)
    }

    @Test
    fun `when the position was wrong all along the track moves over without inventing distance`() {
        // The first 40 s are reported 400 m away from where the runner really is.
        for (seed in 1L..6L) {
            val r = simulate(Route.straight(2_000.0, 3.0), GpsModel.OPEN_SKY, seed) { t, s -> if (t.second < 40) s.moved(0.0, -400.0) else s }
            assertTrue("seed $seed: ${r.stats.distanceM}", abs(r.stats.distanceM - 2_000) < 60)
            val segments = r.events.points().map { it.segment }.distinct()
            assertEquals("the false jump is not drawn as a line", 2, segments.size)
        }
    }

    @Test
    fun `a tunnel is bridged with a straight line`() {
        for (seed in 1L..8L) {
            val r = simulate(Route.straight(3_000.0, 3.0), GpsModel.SUBURB, seed) { t, s -> if (t.second in 400..490) null else s }
            assertTrue("seed $seed: ${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) < 1.5)
            assertTrue("time in the tunnel counts", abs(r.movingErrorS) <= 5)
            assertEquals(1, r.events.count { it is EngineEvent.SignalLost })
            assertEquals(1, r.events.count { it is EngineEvent.SignalRegained })
        }
    }

    @Test
    fun `waiting indoors without signal is not moving time`() {
        val r = simulate(Route().run(500.0, 3.0).stand(300).run(500.0, 3.0), GpsModel.OPEN_SKY, 4) { t, s -> if (t.second in 168..460) null else s }
        assertTrue("moving time off by ${r.movingErrorS}", abs(r.movingErrorS) <= 12)
        assertTrue("${r.stats.distanceM}", abs(r.stats.distanceM - 1_000) < 25)
    }

    @Test
    fun `losing the signal while auto-paused does not stop the run from resuming`() {
        val r = simulate(Route().run(400.0, 3.0).stand(120).run(400.0, 3.0), GpsModel.OPEN_SKY, 7) { t, s -> if (t.second in 160..200) null else s }
        assertEquals(1, r.events.count { it is EngineEvent.AutoPaused })
        assertEquals(1, r.events.count { it is EngineEvent.AutoResumed })
        assertEquals(800.0, r.stats.distanceM, 20.0)
    }

    @Test
    fun `imprecise fixes are ignored but a long weak spell still records the way`() {
        val r = simulate(Route.straight(3_000.0, 3.0), GpsModel.SUBURB, 3) { t, s -> if (t.second in 100..600) s.copy(accuracyM = 45.0) else s }
        assertTrue("${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) < 3.0)
    }

    @Test
    fun `duplicate, late and nonsensical fixes are harmless`() {
        var last: LocationSample? = null
        val r = simulate(Route.straight(1_000.0, 3.0), GpsModel.OPEN_SKY, 9) { t, s ->
            when (t.second % 10) {
                3 -> s.copy(latitude = Double.NaN)
                5 -> last
                7 -> s.copy(accuracyM = 0.0)
                8 -> s.copy(elapsedMs = s.elapsedMs - 30_000)
                else -> s.also { last = it }
            }
        }
        assertTrue("${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) < 2.0)
    }

    @Test
    fun `a cached position from before the start is not used`() {
        val engine = TrackingEngine(EngineConfig())
        engine.start(1_000_000, 0)
        engine.onLocation(LocationSample(10.0, 10.0, 0, 900_000, 4.0))
        assertEquals(null, engine.snapshot(1_000_000).position)
        engine.onLocation(LocationSample(23.79, 90.40, 0, 1_001_000, 4.0))
        assertEquals(23.79, checkNotNull(engine.snapshot(1_001_000).position).latitude, 1e-6)
    }

    @Test
    fun `sprinting cyclists are not mistaken for GPS errors`() {
        val r = simulate(Route.straight(8_000.0, 14.0), GpsModel.OPEN_SKY, 2, EngineConfig(ActivityType.CYCLE))
        assertTrue("${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) < 1.0)
        assertEquals(14.0, r.stats.averageSpeedMps, 0.3)
    }

    @Test
    fun `crossing the date line and the equator works`() {
        val route = Route().turn(60.0).run(1_500.0, 3.0)
        val engine = TrackingEngine(EngineConfig())
        val feed = GpsFeed(GpsModel.OPEN_SKY, 1, originLatitude = -0.003, originLongitude = 179.995)
        engine.start(0, 0)
        route.truth.forEach { engine.onLocation(feed.sample(it, it.second * 1_000L, 0)) }
        assertEquals(1_500.0, engine.snapshot(route.truth.last().second * 1_000L).distanceM, 15.0)
    }
}
