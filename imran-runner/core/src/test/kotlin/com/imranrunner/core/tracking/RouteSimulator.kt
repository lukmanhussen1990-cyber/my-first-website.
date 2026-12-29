package com.imranrunner.core.tracking

import com.imranrunner.core.geo.LocalFrame
import com.imranrunner.core.model.LocationSample
import java.util.Random
import kotlin.math.PI
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Controlled test routes: the true path is known exactly, and GPS readings are derived from it with a
 * realistic error model. Real GPS error is mostly a slow wander (satellite geometry, atmosphere,
 * reflections) with a little jitter on top, so both are modelled; white noise alone would be too easy.
 */
class GpsModel(
    val name: String,
    /** Slow wander, metres per axis, and how long it stays correlated. */
    val wanderM: Double,
    val wanderSeconds: Double,
    val jitterM: Double,
    /** Null means the phone reports no speed at all. */
    val speedNoiseMps: Double? = 0.25,
    val bearingNoiseDeg: Double = 6.0,
    val intervalS: Int = 1,
) {
    companion object {
        val OPEN_SKY = GpsModel("open sky", 2.0, 40.0, 0.5)
        val SUBURB = GpsModel("suburb", 3.5, 30.0, 0.9)
        val CITY = GpsModel("dense city", 6.0, 25.0, 1.8, speedNoiseMps = 0.45, bearingNoiseDeg = 12.0)
        val NO_SPEED = GpsModel("no speed", 2.5, 30.0, 0.8, speedNoiseMps = null)
    }
}

/** One second of ground truth. */
class Truth(val second: Int, val x: Double, val y: Double, val distance: Double, val speed: Double, val heading: Double, val altitude: Double)

class Route {
    private val seconds = ArrayList<Truth>()
    private var x = 0.0
    private var y = 0.0
    private var heading = 0.0
    private var distance = 0.0
    var altitude = 10.0

    val truth: List<Truth> get() = seconds
    val distanceM: Double get() = distance
    var movingSeconds = 0
        private set

    init {
        seconds += Truth(0, 0.0, 0.0, 0.0, 0.0, 0.0, altitude)
    }

    private fun push(speed: Double) {
        seconds += Truth(seconds.size, x, y, distance, speed, heading, altitude)
    }

    /** Runs [meters], turning by [turnPerMeter] degrees as it goes and climbing by [climbPerMeter]. */
    fun run(meters: Double, speed: Double, turnPerMeter: Double = 0.0, climbPerMeter: Double = 0.0, sway: Double = 0.0): Route {
        val end = distance + meters
        while (distance < end - 1e-6) {
            val v = speed * (1 + sway * sin(seconds.size / 11.0))
            // Integrated in small steps so that curves have their exact length.
            var left = minOf(v, end - distance)
            while (left > 1e-9) {
                val d = minOf(0.25, left)
                heading = (heading + turnPerMeter * d) % 360.0
                x += d * sin(heading * PI / 180)
                y += d * cos(heading * PI / 180)
                distance += d
                altitude += climbPerMeter * d
                left -= d
            }
            movingSeconds++
            push(v)
        }
        return this
    }

    fun turn(degrees: Double): Route {
        heading = (heading + degrees + 360) % 360
        return this
    }

    fun stand(secondsStill: Int): Route {
        repeat(secondsStill) { push(0.0) }
        return this
    }

    companion object {
        fun straight(meters: Double, speed: Double) = Route().run(meters, speed, sway = 0.06)

        /** A 400 m athletics track. */
        fun track(laps: Double, speed: Double): Route {
            val r = Route()
            repeat((laps * 2).toInt()) {
                r.run(100.0, speed, sway = 0.04)
                r.run(100.0, speed, turnPerMeter = 1.8, sway = 0.04)
            }
            return r
        }

        /** Right-angle corners every [block] metres, the hardest shape for a smoothing filter. */
        fun cityBlocks(blocks: Int, block: Double, speed: Double): Route {
            val r = Route()
            repeat(blocks) {
                r.run(block, speed, sway = 0.05)
                r.turn(if (it % 4 < 2) 90.0 else -90.0)
            }
            return r
        }

        /** Gentle bends in both directions, like a lakeside path. */
        fun parkLoop(meters: Double, speed: Double): Route {
            val r = Route()
            var i = 0
            while (r.distanceM < meters - 1) {
                r.run(minOf(70.0, meters - r.distanceM), speed, turnPerMeter = if (i++ % 3 == 2) -0.7 else 0.9, sway = 0.08)
            }
            return r
        }
    }
}

class GpsFeed(private val model: GpsModel, seed: Long, originLatitude: Double = 23.7937, originLongitude: Double = 90.4066) {
    private val random = Random(seed)
    private val frame = LocalFrame(originLatitude, originLongitude)
    private var wx = random.nextGaussian() * model.wanderM
    private var wy = random.nextGaussian() * model.wanderM
    private var wz = random.nextGaussian() * model.wanderM * 1.8

    fun sample(t: Truth, elapsedMs: Long, wallMs: Long, offsetX: Double = 0.0, offsetY: Double = 0.0): LocationSample {
        val keep = exp(-model.intervalS / model.wanderSeconds)
        val push = sqrt(1 - keep * keep)
        wx = wx * keep + random.nextGaussian() * model.wanderM * push
        wy = wy * keep + random.nextGaussian() * model.wanderM * push
        wz = wz * keep + random.nextGaussian() * model.wanderM * 1.8 * push
        val ex = wx + random.nextGaussian() * model.jitterM + offsetX
        val ey = wy + random.nextGaussian() * model.jitterM + offsetY
        val sigma = hypot(model.wanderM, model.jitterM)
        val speed = model.speedNoiseMps?.let { max(0.0, t.speed + random.nextGaussian() * if (t.speed == 0.0) it * 0.4 else it) }
        return LocationSample(
            latitude = frame.latitude(t.y + ey),
            longitude = frame.longitude(t.x + ex),
            timeMs = wallMs,
            elapsedMs = elapsedMs,
            accuracyM = 1.51 * sigma * (0.8 + 0.5 * random.nextDouble()),
            altitudeM = t.altitude + wz + random.nextGaussian() * model.jitterM,
            verticalAccuracyM = 1.5 * sigma,
            speedMps = speed,
            speedAccuracyMps = model.speedNoiseMps?.let { it * 1.3 },
            bearingDeg = if (speed != null && speed > 0.3) (t.heading + random.nextGaussian() * model.bearingNoiseDeg + 360) % 360 else null,
            bearingAccuracyDeg = model.bearingNoiseDeg * 1.2,
        )
    }
}

class RunResult(val engine: TrackingEngine, val events: List<EngineEvent>, val stats: LiveStats, val truthDistance: Double, val truthMovingMs: Long) {
    val distanceErrorPercent: Double get() = (stats.distanceM - truthDistance) / truthDistance * 100
    val movingErrorS: Double get() = (stats.movingMs - truthMovingMs) / 1_000.0
}

/** Feeds a whole route through the engine, second by second, the way the service does. */
fun simulate(
    route: Route,
    model: GpsModel,
    seed: Long,
    config: EngineConfig = EngineConfig(),
    /** Returns null to drop the fix of that second, e.g. in a tunnel. */
    tamper: (Truth, LocationSample) -> LocationSample? = { _, s -> s },
): RunResult {
    val startElapsed = 1_000_000L
    val startWall = 1_734_400_000_000L
    val engine = TrackingEngine(config)
    val feed = GpsFeed(model, seed)
    val events = ArrayList<EngineEvent>()
    engine.start(startElapsed, startWall)
    for (t in route.truth) {
        val now = startElapsed + t.second * 1_000L
        if (t.second % model.intervalS == 0) {
            tamper(t, feed.sample(t, now, startWall + t.second * 1_000L))?.let(engine::onLocation)
        }
        engine.tick(now)
        events += engine.drainEvents()
    }
    val end = startElapsed + route.truth.last().second * 1_000L
    engine.pause(end)
    engine.finish(end)
    events += engine.drainEvents()
    return RunResult(engine, events, engine.snapshot(end), route.distanceM, route.movingSeconds * 1_000L)
}

/** Mean signed error, mean absolute error and worst error over many independent GPS histories. */
class ErrorSummary(errors: List<Double>) {
    val bias = errors.average()
    val meanAbs = errors.map { kotlin.math.abs(it) }.average()
    val worst = errors.maxOf { kotlin.math.abs(it) }
    override fun toString() = "bias %+.2f  mean %.2f  worst %.2f".format(bias, meanAbs, worst)
}
