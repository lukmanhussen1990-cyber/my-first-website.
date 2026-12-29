package com.imranrunner.core.tracking

import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.BodyProfile
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.UnitSystem
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Pause, resume, laps, goals, splits, sensors and crash recovery. */
class SessionTest {
    private class Session(val route: Route, val config: EngineConfig = EngineConfig(), seed: Long = 1, model: GpsModel = GpsModel.OPEN_SKY) {
        var engine = TrackingEngine(config)
        val feed = GpsFeed(model, seed)
        val events = ArrayList<EngineEvent>()
        val wall0 = 1_734_400_000_000L

        fun at(second: Int) = 50_000L + second * 1_000L

        fun play(from: Int, to: Int, each: (Int) -> Unit = {}) {
            for (t in route.truth.subList(from, minOf(to, route.truth.size))) {
                engine.onLocation(feed.sample(t, at(t.second), wall0 + t.second * 1_000L))
                engine.tick(at(t.second))
                each(t.second)
                events += engine.drainEvents()
            }
        }
    }

    @Test
    fun `manual pause excludes both time and distance`() {
        val s = Session(Route.straight(2_400.0, 3.0))
        s.engine.start(s.at(0), s.wall0)
        s.play(0, 200)
        s.engine.pause(s.at(200))
        assertEquals(Phase.PAUSED, s.engine.phase)
        val atPause = s.engine.snapshot(s.at(200))
        s.play(200, 400) // walks 600 m to a shop with the run paused
        val during = s.engine.snapshot(s.at(399))
        assertEquals(atPause.distanceM, during.distanceM, 0.001)
        assertEquals(atPause.movingMs, during.movingMs)
        assertTrue("elapsed time keeps counting", during.elapsedMs - atPause.elapsedMs == 199_000L)
        s.engine.resume(s.at(400))
        s.play(400, 600)
        val end = s.engine.snapshot(s.at(599))
        assertEquals(1_200.0, end.distanceM, 12.0)
        assertEquals(400.0, end.movingMs / 1_000.0, 3.0)
        assertEquals(599.0, end.elapsedMs / 1_000.0, 0.1)
        assertEquals(end.elapsedMs - end.movingMs, end.pausedMs)
        val segments = s.events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point.segment }.distinct()
        assertEquals("the walk to the shop is not drawn", listOf(0, 1), segments)
    }

    @Test
    fun `kilometre splits add up and are announced when crossed`() {
        val r = simulate(Route.straight(5_250.0, 3.333), GpsModel.OPEN_SKY, 3)
        val splits = r.events.filterIsInstance<EngineEvent.SplitCompleted>()
        assertEquals(listOf(1, 2, 3, 4, 5), splits.map { it.split.index })
        splits.forEach { assertEquals(300.0, it.split.movingMs / 1_000.0, 6.0) }
        assertEquals(splits.sumOf { it.split.movingMs }, splits.last().totalMovingMs)
        assertEquals(r.stats.splits, splits.map { it.split })
    }

    @Test
    fun `mile splits are used when miles are chosen`() {
        val r = simulate(Route.straight(5_000.0, 3.333), GpsModel.OPEN_SKY, 3, EngineConfig(unit = UnitSystem.IMPERIAL))
        val splits = r.events.filterIsInstance<EngineEvent.SplitCompleted>()
        assertEquals(3, splits.size)
        assertEquals(1_609.344 / 3.333, splits[0].split.movingMs / 1_000.0, 8.0)
    }

    @Test
    fun `manual laps cover the whole run`() {
        val s = Session(Route.straight(1_500.0, 3.0))
        s.engine.start(s.at(0), s.wall0)
        s.play(0, 101)
        assertNotNull(s.engine.lap(s.at(100)))
        assertNull("a double tap is not a lap", s.engine.lap(s.at(100)))
        s.play(101, 301)
        s.engine.lap(s.at(300))
        s.play(301, 401)
        s.engine.pause(s.at(400))
        s.engine.finish(s.at(400))
        val stats = s.engine.snapshot(s.at(400))
        assertEquals(3, stats.laps.size)
        assertEquals(stats.distanceM, stats.laps.sumOf { it.distanceM }, 3.0)
        assertEquals(stats.movingMs, stats.laps.sumOf { it.movingMs })
        assertEquals(600.0, stats.laps[1].distanceM, 12.0)
    }

    @Test
    fun `goals fire halfway and at the end, once`() {
        val goals = mapOf(
            RunGoal(GoalType.DISTANCE, 3_000.0) to 3_000.0,
            RunGoal(GoalType.DURATION, 900.0) to 2_700.0,
        )
        for ((goal, expectedDistance) in goals) {
            val s = Session(Route.straight(4_000.0, 3.0), EngineConfig(goal = goal))
            s.engine.start(s.at(0), s.wall0)
            var reachedAt = 0.0
            for (t in 0 until s.route.truth.size) {
                s.play(t, t + 1)
                if (reachedAt == 0.0 && s.events.any { it is EngineEvent.GoalReached }) reachedAt = s.engine.snapshot(s.at(t)).distanceM
            }
            assertEquals(1, s.events.count { it is EngineEvent.GoalHalfway })
            assertEquals(1, s.events.count { it is EngineEvent.GoalReached })
            assertEquals(expectedDistance, reachedAt, 30.0)
            assertEquals(1.0, s.engine.snapshot(s.at(s.route.truth.size - 1)).goalProgress, 0.0)
        }
    }

    @Test
    fun `a calorie goal uses estimated energy`() {
        val r = simulate(Route.straight(5_000.0, 3.333), GpsModel.OPEN_SKY, 1, EngineConfig(goal = RunGoal(GoalType.CALORIES, 200.0)))
        assertEquals(1, r.events.count { it is EngineEvent.GoalReached })
        // ACSM: 5 km in 25 min at 70 kg is about 380 kcal.
        assertEquals(380.0, r.stats.calories, 20.0)
    }

    @Test
    fun `heart rate is averaged over time and disappears when the strap does`() {
        val s = Session(Route.straight(1_500.0, 3.0), EngineConfig(body = BodyProfile(weightKg = 70.0)))
        s.engine.start(s.at(0), s.wall0)
        s.play(0, 300) { s.engine.onHeartRate(if (it < 150) 140 else 160, s.at(it)) }
        val live = s.engine.snapshot(s.at(300))
        assertEquals(160, live.heartRate)
        assertEquals(150, live.averageHeartRate)
        assertEquals(160, live.maxHeartRate)
        assertNull(s.engine.snapshot(s.at(320)).heartRate)
        s.engine.onHeartRate(0, s.at(321))
        assertEquals("0 bpm means no skin contact, not a reading", 150, s.engine.snapshot(s.at(321)).averageHeartRate)
    }

    @Test
    fun `steps and cadence come from the step sensor`() {
        val s = Session(Route.straight(1_200.0, 3.0))
        s.engine.start(s.at(0), s.wall0)
        assertNull("no sensor, no number", s.engine.snapshot(s.at(0)).steps)
        s.engine.onSteps(0, s.at(0))
        s.play(0, 200) { s.engine.onSteps(if (it % 2 == 0) 3 else 2, s.at(it)) }
        val live = s.engine.snapshot(s.at(199))
        assertEquals(500, live.steps)
        assertEquals(150.0, checkNotNull(live.cadence).toDouble(), 8.0)
    }

    @Test
    fun `cycling has no steps`() {
        val s = Session(Route.straight(1_200.0, 6.0), EngineConfig(ActivityType.CYCLE))
        s.engine.start(s.at(0), s.wall0)
        s.play(0, 50) { s.engine.onSteps(2, s.at(it)) }
        assertNull(s.engine.snapshot(s.at(49)).steps)
    }

    @Test
    fun `a barometer measures climb`() {
        val up = Route().run(1_000.0, 3.0, climbPerMeter = 0.05).run(1_000.0, 3.0, climbPerMeter = -0.05)
        val s = Session(up)
        s.engine.start(s.at(0), s.wall0)
        s.play(0, up.truth.size) { second ->
            val h = up.truth[second].altitude + if (second % 2 == 0) 0.2 else -0.2
            s.engine.onPressure(1_013.25 * Math.pow(1 - h / 44_330.0, 5.255), s.at(second))
        }
        val stats = s.engine.snapshot(s.at(up.truth.size - 1))
        assertEquals(50.0, stats.elevationGainM, 3.0)
        assertEquals(50.0, stats.elevationLossM, 4.0)
    }

    @Test
    fun `GPS altitude finds real hills and does not invent them on flat ground`() {
        for (seed in 1L..6L) {
            val flat = simulate(Route.straight(5_000.0, 3.0), GpsModel.OPEN_SKY, seed).stats
            assertTrue("flat run climbed ${flat.elevationGainM} m", flat.elevationGainM < 45)
            val hilly = simulate(Route().run(2_000.0, 3.0, climbPerMeter = 0.05), GpsModel.OPEN_SKY, seed).stats
            assertEquals(100.0, hilly.elevationGainM, 16.0)
        }
    }

    @Test
    fun `maximum speed is a held speed, not a spike`() {
        val r = simulate(Route.straight(1_500.0, 3.0), GpsModel.OPEN_SKY, 4) { t, s -> if (t.second == 200) s.copy(speedMps = 9.5) else s }
        assertTrue("${r.stats.maxSpeedMps}", r.stats.maxSpeedMps in 3.0..4.2)
    }

    @Test
    fun `a killed app picks the run up where it was`() {
        val s = Session(Route.straight(2_850.0, 3.0))
        s.engine.start(s.at(0), s.wall0)
        s.play(0, 400)
        val json = Json.encodeToString(EngineCheckpoint.serializer(), s.engine.checkpoint(s.at(399), s.wall0 + 399_000))
        // The process dies for 40 s while the runner keeps going.
        val saved = Json.decodeFromString(EngineCheckpoint.serializer(), json)
        s.engine = TrackingEngine.restore(saved, s.at(440), s.wall0 + 440_000, keepRecording = true)
        s.play(440, s.route.truth.size)
        val end = s.engine.snapshot(s.at(s.route.truth.size - 1))
        assertEquals(2_850.0, end.distanceM, 35.0)
        assertEquals(950.0, end.movingMs / 1_000.0, 5.0)
        assertEquals(950.0, end.elapsedMs / 1_000.0, 1.0)
        assertEquals("splits survive", 2, end.splits.size)
    }

    @Test
    fun `a run found the next morning comes back paused with its numbers intact`() {
        val s = Session(Route.straight(1_500.0, 3.0))
        s.engine.start(s.at(0), s.wall0)
        s.play(0, 300)
        val before = s.engine.snapshot(s.at(299))
        val saved = s.engine.checkpoint(s.at(299), s.wall0 + 299_000)
        // The phone rebooted, so its monotonic clock starts again from zero.
        val back = TrackingEngine.restore(saved, 5_000, s.wall0 + 40_000_000, keepRecording = false)
        val after = back.snapshot(6_000)
        assertEquals(Phase.PAUSED, back.phase)
        assertEquals(before.distanceM, after.distanceM, 3.0)
        assertEquals(before.movingMs / 1_000.0, after.movingMs / 1_000.0, 0.5)
        back.finish(7_000)
        assertEquals(Phase.FINISHED, back.phase)
    }

    @Test
    fun `controls pressed at the wrong moment do nothing`() {
        val engine = TrackingEngine(EngineConfig())
        engine.pause(0)
        engine.resume(0)
        engine.finish(0)
        assertEquals(Phase.IDLE, engine.phase)
        engine.start(0, 0)
        engine.resume(1_000)
        assertEquals(Phase.RECORDING, engine.phase)
        engine.pause(2_000)
        engine.pause(3_000)
        assertEquals(2_000L, engine.snapshot(9_000).movingMs)
        engine.finish(10_000)
        engine.resume(11_000)
        assertEquals(Phase.FINISHED, engine.phase)
        assertEquals(10_000L, engine.snapshot(99_000).elapsedMs)
    }

    @Test
    fun `moving time and distance never go backwards in the recorded track`() {
        for (seed in 1L..6L) {
            val route = Route.parkLoop(800.0, 3.0).stand(30).run(500.0, 2.8).stand(20).run(400.0, 3.5)
            val points = simulate(route, GpsModel.CITY, seed).events.filterIsInstance<EngineEvent.PointRecorded>().map { it.point }
            assertTrue(points.zipWithNext().all { (a, b) -> b.distanceM >= a.distanceM && b.movingMs >= a.movingMs && b.timeMs >= a.timeMs })
        }
    }
}
