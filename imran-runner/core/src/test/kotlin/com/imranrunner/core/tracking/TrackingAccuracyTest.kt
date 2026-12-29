package com.imranrunner.core.tracking

import com.imranrunner.core.model.ActivityType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/** Limits on how far recorded numbers may be from a known truth. */
class TrackingAccuracyTest {
    private val run = EngineConfig()

    private fun distanceErrors(route: () -> Route, model: GpsModel, config: EngineConfig = run) =
        ErrorSummary((1L..12L).map { simulate(route(), model, it, config).distanceErrorPercent })

    private fun assertWithin(name: String, e: ErrorSummary, mean: Double, worst: Double) {
        assertTrue("$name: $e", e.meanAbs <= mean && e.worst <= worst)
    }

    @Test
    fun `distance is within one percent under open sky for every route shape`() {
        assertWithin("straight", distanceErrors({ Route.straight(5_000.0, 3.33) }, GpsModel.OPEN_SKY), 0.5, 1.0)
        assertWithin("track", distanceErrors({ Route.track(12.5, 3.33) }, GpsModel.OPEN_SKY), 0.5, 1.0)
        assertWithin("blocks", distanceErrors({ Route.cityBlocks(50, 100.0, 3.33) }, GpsModel.OPEN_SKY), 0.5, 1.0)
        assertWithin("park", distanceErrors({ Route.parkLoop(5_000.0, 3.0) }, GpsModel.OPEN_SKY), 0.5, 1.0)
    }

    @Test
    fun `distance stays usable between tall buildings`() {
        assertWithin("track", distanceErrors({ Route.track(12.5, 3.33) }, GpsModel.CITY), 1.5, 3.0)
        assertWithin("blocks", distanceErrors({ Route.cityBlocks(50, 100.0, 3.33) }, GpsModel.CITY), 1.5, 3.0)
    }

    @Test
    fun `walks and rides are as accurate as runs`() {
        assertWithin("walk", distanceErrors({ Route.parkLoop(2_000.0, 1.35) }, GpsModel.OPEN_SKY, EngineConfig(ActivityType.WALK)), 0.7, 1.5)
        assertWithin("ride", distanceErrors({ Route.parkLoop(15_000.0, 7.0) }, GpsModel.OPEN_SKY, EngineConfig(ActivityType.CYCLE)), 0.7, 1.5)
    }

    @Test
    fun `a phone that reports no speed still works`() {
        assertWithin("park", distanceErrors({ Route.parkLoop(5_000.0, 3.0) }, GpsModel.NO_SPEED), 2.0, 3.0)
    }

    @Test
    fun `turning round loses nothing`() {
        // Out and back twenty times, slowing into and out of each turn as people do.
        val shuttle = { Route().apply { repeat(20) { run(4.0, 2.0); run(92.0, 3.3); run(4.0, 2.0); turn(180.0) } } }
        assertWithin("shuttle", distanceErrors(shuttle, GpsModel.OPEN_SKY), 1.5, 2.5)
    }

    @Test
    fun `battery saver keeps the distance honest`() {
        val slow = GpsModel("5 s", 2.0, 40.0, 0.5, intervalS = 5)
        val config = EngineConfig(accuracy = AccuracyMode.BATTERY_SAVER)
        assertWithin("park", distanceErrors({ Route.parkLoop(5_000.0, 3.0) }, slow, config), 1.5, 3.0)
    }

    @Test
    fun `average pace and moving time match the truth`() {
        for (seed in 1L..8L) {
            val r = simulate(Route.straight(5_000.0, 3.333), GpsModel.SUBURB, seed)
            assertTrue("moving time off by ${r.movingErrorS} s", abs(r.movingErrorS) <= 5)
            val pace = checkNotNull(r.stats.averagePaceSecPerKm)
            assertEquals(300.0, pace, 4.0)
        }
    }

    @Test
    fun `current pace follows a change of speed within twenty seconds`() {
        val route = Route().run(600.0, 2.5).run(900.0, 4.0)
        val engine = TrackingEngine(run)
        engine.start(0, 0)
        val feed = GpsFeed(GpsModel.OPEN_SKY, 3)
        val change = route.truth.first { it.speed > 3.9 }.second
        for (t in route.truth) {
            engine.onLocation(feed.sample(t, t.second * 1_000L, t.second * 1_000L))
            val pace = engine.snapshot(t.second * 1_000L).currentPaceSecPerKm
            if (t.second in 40 until change) assertEquals("steady at ${t.second}", 400.0, checkNotNull(pace), 45.0)
            if (t.second > change + 20) assertEquals("faster at ${t.second}", 250.0, checkNotNull(pace), 25.0)
        }
    }

    @Test
    fun `standing still for ten minutes adds almost nothing`() {
        for (model in listOf(GpsModel.OPEN_SKY, GpsModel.SUBURB, GpsModel.CITY, GpsModel.NO_SPEED)) {
            for (seed in 1L..8L) {
                val r = simulate(Route().run(200.0, 3.0).stand(600), model, seed)
                val extra = r.stats.distanceM - 200
                assertTrue("${model.name} seed $seed: $extra m of phantom distance", extra < if (model.name == "no speed") 45 else 25)
            }
        }
    }

    @Test
    fun `traffic lights do not count as moving time`() {
        for (seed in 1L..10L) {
            val route = Route()
            repeat(6) { route.run(500.0, 3.2).stand(45) }
            route.run(500.0, 3.2)
            val r = simulate(route, GpsModel.SUBURB, seed)
            assertTrue("seed $seed: moving time off by ${r.movingErrorS} s", abs(r.movingErrorS) <= 15)
            assertTrue("seed $seed: distance off by ${r.distanceErrorPercent} %", abs(r.distanceErrorPercent) <= 2.0)
            assertEquals("seed $seed", 6, r.events.count { it is EngineEvent.AutoPaused })
            assertEquals("seed $seed", 6, r.events.count { it is EngineEvent.AutoResumed })
        }
    }

    @Test
    fun `steady running never triggers auto-pause`() {
        for (model in listOf(GpsModel.OPEN_SKY, GpsModel.SUBURB, GpsModel.CITY)) for (seed in 1L..8L) {
            val r = simulate(Route.parkLoop(3_000.0, 2.0), model, seed)
            assertEquals("${model.name} seed $seed", 0, r.events.count { it is EngineEvent.AutoPaused })
        }
    }

    @Test
    fun `with auto-pause off the clock keeps running but standing still adds no distance`() {
        val r = simulate(Route().run(300.0, 3.0).stand(120).run(300.0, 3.0), GpsModel.OPEN_SKY, 5, EngineConfig(autoPause = false))
        assertTrue(r.events.none { it is EngineEvent.AutoPaused })
        assertEquals(320.0, r.stats.movingMs / 1_000.0, 3.0)
        assertEquals(600.0, r.stats.distanceM, 12.0)
    }
}
