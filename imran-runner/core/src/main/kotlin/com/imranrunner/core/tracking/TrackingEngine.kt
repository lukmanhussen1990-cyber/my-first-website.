package com.imranrunner.core.tracking

import com.imranrunner.core.geo.Geodesy
import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.LocationSample
import com.imranrunner.core.model.Split
import com.imranrunner.core.model.TrackPoint
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/**
 * Records one activity from raw sensor readings.
 *
 * The engine holds no clock, thread or Android type: every method takes the time it happened, so a run
 * can be replayed exactly in a test. It is not thread-safe; one thread must own it.
 *
 * `elapsed` arguments are monotonic milliseconds (Android's elapsedRealtime), `wall` is UTC.
 */
class TrackingEngine(val config: EngineConfig) {
    private val profile = TrackingProfile.of(config.activity)
    private val filter = PositionFilter(profile, config.accuracy.accuracyGateM)
    private val motion = MotionDetector(profile)
    private val elevation = ElevationTracker()
    private val events = ArrayDeque<EngineEvent>()

    var phase = Phase.IDLE
        private set
    var startedAtMs = 0L
        private set
    var distanceM = 0.0
        private set

    // Time. Elapsed time is anchored to the monotonic clock; moving time is a sum of open intervals.
    private var startElapsed = 0L
    private var finishedElapsed = -1L
    private var movingAccumulated = 0L
    private var movingSince = NOT_MOVING
    private var clockStoppedAt = Long.MIN_VALUE
    /** Fixes older than this belong to whatever happened before the activity began. */
    private var ignoreFixesBefore = Long.MIN_VALUE

    // Position. Distance is the sum of the chords between corners, plus the open chord to the runner.
    private var corner: GeoPoint? = null
    private var farthest: GeoPoint? = null
    private var farthestM = 0.0
    private var cornersM = 0.0
    private var lastRecorded: GeoPoint? = null
    private var movingAtLastUpdate = 0L
    private var segment = 0
    private var current: GeoPoint? = null
    private var bearing: Double? = null
    private var lastAcceptedElapsed = Long.MIN_VALUE / 2
    private var lastAccuracy: Double? = null
    private var signalLost = false
    private var watchSignalFrom = 0L
    private val signalLostAfterMs = SIGNAL_LOST_MS + config.accuracy.intervalMs + config.accuracy.maxBatchDelayMs
    /** Set after a crash: the last stored position, to be joined to the next fix if plausible. */
    private var interruptedAt: Interruption? = null

    // Derived metrics.
    private var calories = 0.0
    private var speed = 0.0
    private val recentSpeeds = ArrayDeque<Double>()
    private var maxSpeed = 0.0
    private val progress = ArrayDeque<LongArray>()
    private var heartRate = 0
    private var heartRateAt = Long.MIN_VALUE / 2
    private var heartWeighted = 0.0
    private var heartWeightMs = 0L
    private var maxHeartRate = 0
    private var steps: Int? = null
    private val stepTimes = ArrayDeque<Pair<Long, Int>>()
    private var altitudeAtCommit: Double? = null

    // Splits, laps and goal.
    private val splits = ArrayList<Split>()
    private var splitStartMoving = 0L
    private var splitGainStart = 0.0
    private var splitHeartWeighted = 0.0
    private var splitHeartMs = 0L
    private val laps = ArrayList<Lap>()
    private var lapStartDistance = 0.0
    private var lapStartMoving = 0L
    private var halfwayAnnounced = false
    private var goalAnnounced = false

    private data class Interruption(val latitude: Double, val longitude: Double, val gapMs: Long, val restoredElapsed: Long)

    // region Control

    fun start(elapsed: Long, wall: Long) {
        check(phase == Phase.IDLE) { "Already started" }
        phase = Phase.RECORDING
        startedAtMs = wall
        startElapsed = elapsed
        movingSince = elapsed
        watchSignalFrom = elapsed
        ignoreFixesBefore = elapsed - 3_000
    }

    fun pause(elapsed: Long) {
        if (phase != Phase.RECORDING && phase != Phase.AUTO_PAUSED) return
        closeStretch(elapsed)
        phase = Phase.PAUSED
        clearMomentary()
    }

    fun resume(elapsed: Long) {
        if (phase != Phase.PAUSED) return
        phase = Phase.RECORDING
        segment++
        corner = null
        motion.reset()
        elevation.interrupt()
        movingSince = elapsed
        watchSignalFrom = elapsed
        // Use the position being tracked during the pause, unless it has gone stale.
        val here = current
        if (here != null && elapsed - lastAcceptedElapsed <= 2_500) {
            setCorner(here)
            movingAtLastUpdate = movingMs(elapsed)
            record(elapsed, here)
        }
    }

    fun lap(elapsed: Long): Lap? {
        if (phase != Phase.RECORDING && phase != Phase.AUTO_PAUSED) return null
        val moving = movingMs(elapsed)
        val distance = displayDistance()
        if (moving - lapStartMoving < 1_000) return null
        val lap = Lap(laps.size + 1, distance - lapStartDistance, moving - lapStartMoving, distance, moving)
        laps += lap
        lapStartDistance = distance
        lapStartMoving = moving
        events += EngineEvent.LapCompleted(lap)
        return lap
    }

    fun finish(elapsed: Long) {
        if (!phase.isActive) return
        if (phase != Phase.PAUSED) closeStretch(elapsed)
        finishedElapsed = elapsed
        phase = Phase.FINISHED
        clearMomentary()
        val moving = movingMs(elapsed)
        // Once laps are in use, the remainder is a lap too, so laps always add up to the whole run.
        if (laps.isNotEmpty() && moving - lapStartMoving >= 1_000) {
            laps += Lap(laps.size + 1, distanceM - lapStartDistance, moving - lapStartMoving, distanceM, moving)
        }
    }

    // endregion

    // region Sensors

    fun onLocation(sample: LocationSample) {
        if (!phase.isActive || sample.elapsedMs < ignoreFixesBefore) return
        val result = filter.process(sample)
        if (result is FilterResult.Rejected) return

        lastAcceptedElapsed = sample.elapsedMs
        lastAccuracy = sample.accuracyM
        if (signalLost) {
            signalLost = false
            events += EngineEvent.SignalRegained
        }

        val recording = phase == Phase.RECORDING && motion.state == MotionDetector.State.MOVING
        elevation.onFix(sample.altitudeM, sample.verticalAccuracyM, sample.elapsedMs, counting = recording)

        val previous = current
        when (result) {
            is FilterResult.Accepted -> {
                moveTo(result.latitude, result.longitude, sample)
                if (phase != Phase.PAUSED) onAccepted(result, previous, sample)
            }
            is FilterResult.Relocated -> {
                moveTo(result.latitude, result.longitude, sample)
                if (phase != Phase.PAUSED) onRelocated(result, sample)
            }
            is FilterResult.Rejected -> Unit
        }
    }

    private fun moveTo(latitude: Double, longitude: Double, sample: LocationSample) {
        current = GeoPoint(latitude, longitude)
        val s = sample.speedMps
        if (sample.bearingDeg != null && s != null && s > 0.5) bearing = sample.bearingDeg
    }

    private fun onAccepted(fix: FilterResult.Accepted, previous: GeoPoint?, sample: LocationSample) {
        val t = sample.elapsedMs
        val here = GeoPoint(fix.latitude, fix.longitude)
        val interruption = interruptedAt
        if (interruption != null) {
            interruptedAt = null
            joinInterruption(interruption, here, t)
        }

        if (corner == null) {
            setCorner(here)
            movingAtLastUpdate = movingMs(t)
            record(t, here)
            return
        }

        if (fix.gapMs > PositionFilter.LONG_GAP_MS) {
            bridgeGap(previous ?: here, here, fix.gapMs, sample)
            return
        }

        val doppler = sample.speedMps?.takeIf { sample.speedAccuracyMps == null || sample.speedAccuracyMps <= 1.5 }
        when (motion.update(MotionDetector.Fix(t, fix.latitude, fix.longitude), doppler)) {
            MotionDetector.Change.STOPPED -> onStopped()
            MotionDetector.Change.STARTED -> onStarted(sample)
            MotionDetector.Change.NONE -> Unit
        }

        updateSpeed(fix.speedMps, doppler != null, t, fix.gapMs)
        if (isMoving) advance(here, t, if (doppler != null) profile.chordM else profile.chordM * NO_SPEED_CHORD_FACTOR)
    }

    private val isMoving: Boolean get() = phase == Phase.RECORDING && motion.state == MotionDetector.State.MOVING

    /** Measures along the open chord and closes it at a corner, a turning point or its full length. */
    private fun advance(here: GeoPoint, t: Long, chord: Double) {
        val from = corner ?: return
        val open = Geodesy.distance(from, here)
        val far = farthest
        if (open >= chord) {
            closeChord(here, open)
        } else if (far != null && open < farthestM - TURN_BACK_M) {
            // They turned round: the chord ends at the farthest point, not here.
            closeChord(far, farthestM)
        } else if (open > farthestM) {
            farthest = here
            farthestM = open
        }
        val last = lastRecorded
        if (last == null || Geodesy.distance(last, here) >= profile.pointSpacingM) {
            raiseDistanceTo(cornersM + openChord(), t)
            record(t, here)
        }
    }

    private fun closeChord(at: GeoPoint, length: Double) {
        cornersM += length
        setCorner(at)
    }

    private fun setCorner(at: GeoPoint) {
        corner = at
        farthest = null
        farthestM = 0.0
    }

    private fun openChord(): Double {
        val from = corner
        val here = current
        return if (from == null || here == null) 0.0 else Geodesy.distance(from, here)
    }

    /** Ends the current chord at [at] and counts it. */
    private fun settle(at: GeoPoint, t: Long) {
        val from = corner
        if (from != null) cornersM += Geodesy.distance(from, at)
        setCorner(at)
        cornersM = max(cornersM, distanceM)
        raiseDistanceTo(cornersM, t)
    }

    private fun onStopped() {
        val since = motion.since
        val at = GeoPoint(since.latitude, since.longitude)
        settle(at, since.elapsedMs)
        speed = 0.0
        progress.clear()
        record(since.elapsedMs, at)
        if (!config.autoPause) return
        // Time is wound back to the moment the runner actually stopped, not when that became certain.
        stopClock(since.elapsedMs)
        phase = Phase.AUTO_PAUSED
        events += EngineEvent.AutoPaused
    }

    private fun onStarted(sample: LocationSample) {
        val since = motion.since
        val at = GeoPoint(since.latitude, since.longitude)
        val stoppedAt = corner ?: at
        val wasPaused = phase == Phase.AUTO_PAUSED
        if (wasPaused) {
            phase = Phase.RECORDING
            movingSince = max(since.elapsedMs, clockStoppedAt)
            events += EngineEvent.AutoResumed
        }
        // While standing still the position drifts. Only a displacement GPS error cannot explain is real.
        val drift = Geodesy.distance(stoppedAt, at)
        if (drift > max(20.0, 2.5 * sample.accuracyM)) {
            if (wasPaused) movingAccumulated += (drift / profile.resumeSpeedMps * 1_000).toLong()
            settle(at, since.elapsedMs)
        } else {
            setCorner(at)
        }
        elevation.interrupt()
    }

    /** Signal came back after a tunnel or a pocket. The straight line is the least they can have covered. */
    private fun bridgeGap(from: GeoPoint, here: GeoPoint, gapMs: Long, sample: LocationSample) {
        val t = sample.elapsedMs
        val travelled = Geodesy.distance(from, here)
        val impliedSpeed = travelled / (gapMs / 1_000.0)
        progress.clear()
        speed = 0.0
        val doppler = sample.speedMps ?: 0.0
        val movingNow = doppler >= profile.pauseSpeedMps
        val moved = impliedSpeed >= profile.pauseSpeedMps * 0.7 && (movingNow || travelled > 2 * sample.accuracyM)
        motion.reset(stopped = phase == Phase.AUTO_PAUSED && !moved)
        if (moved) {
            if (phase == Phase.AUTO_PAUSED) {
                phase = Phase.RECORDING
                val seconds = min(gapMs / 1_000.0, travelled / profile.resumeSpeedMps)
                movingSince = max(t - (seconds * 1_000).toLong(), clockStoppedAt)
                events += EngineEvent.AutoResumed
            }
            settle(from, t - gapMs)
            if (travelled > 3 * sample.accuracyM) {
                settle(here, t)
            } else {
                // Two rough positions close together say little; their speed bounds the distance.
                val believable = 1.25 * max(doppler, filter.recentCruiseSpeed) * gapMs / 1_000.0
                cornersM += min(travelled, believable)
                raiseDistanceTo(cornersM, t)
                setCorner(here)
            }
            record(t, here)
        } else {
            settle(from, t - gapMs)
            if (phase == Phase.RECORDING && config.autoPause) {
                // They were standing somewhere without reception: that time was not spent moving.
                stopClock(t - gapMs)
                movingSince = t
            }
            setCorner(here)
        }
    }

    private fun onRelocated(fix: FilterResult.Relocated, sample: LocationSample) {
        val t = sample.elapsedMs
        val here = GeoPoint(fix.latitude, fix.longitude)
        motion.reset(stopped = phase == Phase.AUTO_PAUSED)
        progress.clear()
        if (phase == Phase.RECORDING && corner != null) {
            // Distance is credited, but the false jump itself is never drawn: a new segment begins.
            cornersM = distanceM + fix.creditedDistanceM
            raiseDistanceTo(cornersM, t)
        }
        segment++
        setCorner(here)
        if (phase == Phase.RECORDING) record(t, here)
    }

    private fun joinInterruption(i: Interruption, here: GeoPoint, t: Long) {
        val was = GeoPoint(i.latitude, i.longitude)
        val travelled = Geodesy.distance(was, here)
        val gapMs = i.gapMs + (t - i.restoredElapsed)
        val implied = travelled / (gapMs / 1_000.0)
        val believable = gapMs <= MAX_JOINED_INTERRUPTION_MS && implied in profile.pauseSpeedMps..profile.maxSpeedMps
        if (believable) {
            movingAccumulated += i.gapMs
            setCorner(was)
            settle(here, t)
            record(t, here)
        } else {
            segment++
            corner = null
        }
    }

    fun onHeartRate(bpm: Int, elapsed: Long) {
        if (bpm !in 25..250) return
        if (phase == Phase.RECORDING) {
            val held = (elapsed - heartRateAt).coerceIn(0, 3_000)
            if (heartRateAt > 0 && held > 0) {
                heartWeighted += bpm.toDouble() * held
                heartWeightMs += held
                splitHeartWeighted += bpm.toDouble() * held
                splitHeartMs += held
            }
            maxHeartRate = max(maxHeartRate, bpm)
        }
        heartRate = bpm
        heartRateAt = elapsed
    }

    /** [count] is the number of steps since the last call. */
    fun onSteps(count: Int, elapsed: Long) {
        if (count <= 0) {
            if (steps == null) steps = 0
            return
        }
        if (phase != Phase.RECORDING && phase != Phase.AUTO_PAUSED) return
        steps = (steps ?: 0) + count
        stepTimes.addLast(elapsed to count)
        while (stepTimes.isNotEmpty() && elapsed - stepTimes.first().first > CADENCE_WINDOW_MS) stepTimes.removeFirst()
    }

    fun onPressure(hectopascals: Double, elapsed: Long) = elevation.onPressure(hectopascals, elapsed)

    /** Call about once a second so that time-based goals and signal loss are noticed without a fix. */
    fun tick(elapsed: Long) {
        if (phase != Phase.RECORDING && phase != Phase.AUTO_PAUSED) return
        if (!signalLost && elapsed - max(lastAcceptedElapsed, watchSignalFrom) > signalLostAfterMs) {
            signalLost = true
            speed = 0.0
            progress.clear()
            events += EngineEvent.SignalLost
        }
        checkGoal(elapsed)
    }

    // endregion

    // region Accounting

    /** Moves the total forward and lets everything that depends on it catch up. It never goes back. */
    private fun raiseDistanceTo(total: Double, t: Long) {
        val step = total - distanceM
        if (step <= 0) return
        val movingNow = max(movingMs(t), movingAtLastUpdate)
        val movingBefore = movingAtLastUpdate
        movingAtLastUpdate = movingNow
        val before = distanceM
        distanceM = total

        val seconds = (movingNow - movingBefore) / 1_000.0
        if (seconds > 0) {
            val altitude = elevation.altitudeM
            val previous = altitudeAtCommit
            val grade = if (altitude != null && previous != null && step > 1) (altitude - previous) / step else 0.0
            val bpm = heartRate.takeIf { t - heartRateAt in 0..HEART_RATE_STALE_MS }
            calories += EnergyModel.kcalPerMinute(config.activity, step / seconds, grade, config.body, bpm) * seconds / 60
        }
        altitudeAtCommit = elevation.altitudeM

        val unit = config.unit.metersPerUnit
        while (distanceM >= (splits.size + 1) * unit) {
            val boundary = (splits.size + 1) * unit
            val at = movingBefore + ((boundary - before) / step * (movingNow - movingBefore)).toLong()
            val split = Split(
                index = splits.size + 1,
                distanceM = unit,
                movingMs = at - splitStartMoving,
                elevationGainM = elevation.gainM - splitGainStart,
                averageHeartRate = if (splitHeartMs > 0) (splitHeartWeighted / splitHeartMs).roundToInt() else null,
            )
            splits += split
            splitStartMoving = at
            splitGainStart = elevation.gainM
            splitHeartWeighted = 0.0
            splitHeartMs = 0
            events += EngineEvent.SplitCompleted(split, boundary, at)
        }
        checkGoal(t)
    }

    private fun record(t: Long, at: GeoPoint) {
        lastRecorded = at
        events += EngineEvent.PointRecorded(
            TrackPoint(
                latitude = at.latitude,
                longitude = at.longitude,
                timeMs = wallAt(t),
                movingMs = movingMs(t),
                distanceM = distanceM,
                altitudeM = elevation.altitudeM,
                speedMps = speed,
                accuracyM = lastAccuracy ?: 0.0,
                heartRate = heartRate.takeIf { t - heartRateAt in 0..HEART_RATE_STALE_MS },
                cadence = cadence(t),
                segment = segment,
            ),
        )
    }

    /** Ends a stretch of movement: the last few metres count and the clock stops. */
    private fun closeStretch(elapsed: Long) {
        if (phase != Phase.RECORDING) return
        val here = current
        if (motion.state == MotionDetector.State.STOPPING) {
            val since = motion.since
            val at = GeoPoint(since.latitude, since.longitude)
            settle(at, since.elapsedMs)
            record(since.elapsedMs, at)
            stopClock(if (config.autoPause) since.elapsedMs else elapsed)
            return
        }
        if (motion.state == MotionDetector.State.MOVING && corner != null && here != null) {
            val t = min(elapsed, lastAcceptedElapsed)
            settle(here, t)
            if (lastRecorded != here) record(t, here)
        }
        stopClock(elapsed)
    }

    /**
     * UTC time of a monotonic instant. Every recorded point uses this one clock, because GPS time and
     * phone time can differ by seconds and mixing them would make time run backwards.
     */
    private fun wallAt(elapsed: Long) = startedAtMs + (elapsed - startElapsed)

    private fun stopClock(at: Long) {
        if (movingSince == NOT_MOVING) return
        movingAccumulated += max(0, at - movingSince)
        movingSince = NOT_MOVING
        clockStoppedAt = at
    }

    private fun movingMs(elapsed: Long): Long =
        movingAccumulated + if (movingSince == NOT_MOVING) 0 else max(0, elapsed - movingSince)

    private fun elapsedMs(elapsed: Long): Long = max(0, (if (finishedElapsed >= 0) finishedElapsed else elapsed) - startElapsed)

    private fun checkGoal(elapsed: Long) {
        if (config.goal.isOpen || goalAnnounced) return
        val p = config.goal.progress(distanceM, movingMs(elapsed), calories)
        if (p >= 1.0) {
            goalAnnounced = true
            halfwayAnnounced = true
            events += EngineEvent.GoalReached
        } else if (p >= 0.5 && !halfwayAnnounced) {
            halfwayAnnounced = true
            if (isWorthHalfway()) events += EngineEvent.GoalHalfway
        }
    }

    private fun isWorthHalfway() = when (config.goal.type) {
        GoalType.OPEN -> false
        GoalType.DISTANCE -> config.goal.value >= 2_000
        GoalType.DURATION -> config.goal.value >= 600
        GoalType.CALORIES -> config.goal.value >= 100
    }

    private fun updateSpeed(filtered: Double, hasDoppler: Boolean, t: Long, gapMs: Long) {
        if (!isMoving) {
            speed = 0.0
            progress.clear()
            recentSpeeds.clear()
            return
        }
        progress.addLast(longArrayOf(t, (displayDistance() * 1_000).toLong()))
        while (progress.size > 2 && t - progress[1][0] >= PACE_WINDOW_MS) progress.removeFirst()
        speed = if (hasDoppler) {
            if (speed <= 0) filtered else speed + (filtered - speed) * (1 - exp(-gapMs / 1_000.0 / SPEED_TIME_CONSTANT_S))
        } else {
            val first = progress.first()
            val seconds = (t - first[0]) / 1_000.0
            if (seconds >= 4) (progress.last()[1] - first[1]) / 1_000.0 / seconds else speed
        }
        // The top speed has to be held for three fixes, so a single wild reading cannot set it.
        recentSpeeds.addLast(speed)
        while (recentSpeeds.size > 3) recentSpeeds.removeFirst()
        if (recentSpeeds.size == 3) maxSpeed = max(maxSpeed, recentSpeeds.min())
    }

    private fun clearMomentary() {
        speed = 0.0
        progress.clear()
        recentSpeeds.clear()
        stepTimes.clear()
    }

    private fun cadence(elapsed: Long): Int? {
        if (steps == null || !config.activity.isOnFoot || phase != Phase.RECORDING) return null
        val recent = stepTimes.filter { elapsed - it.first in 0..CADENCE_WINDOW_MS }
        if (recent.size < 2) return null
        val seconds = (recent.last().first - recent.first().first) / 1_000.0
        if (seconds < 3) return null
        val counted = recent.drop(1).sumOf { it.second }
        return (counted / seconds * 60).roundToInt().takeIf { it in 30..260 }
    }

    /** Recorded distance plus the few metres since the last recorded point. */
    private fun displayDistance(): Double = if (isMoving) max(distanceM, cornersM + openChord()) else distanceM

    // endregion

    // region Output

    fun drainEvents(): List<EngineEvent> {
        if (events.isEmpty()) return emptyList()
        val out = events.toList()
        events.clear()
        return out
    }

    fun snapshot(elapsed: Long): LiveStats {
        val moving = movingMs(elapsed)
        val distance = displayDistance()
        val averageSpeed = if (moving > 0) distance / (moving / 1_000.0) else 0.0
        val fixAge = elapsed - lastAcceptedElapsed
        val signal = if (fixAge > signalLostAfterMs) SignalQuality.NONE else SignalQuality.fromAccuracy(lastAccuracy)
        return LiveStats(
            phase = phase,
            activity = config.activity,
            goal = config.goal,
            distanceM = distance,
            elapsedMs = if (phase == Phase.IDLE) 0 else elapsedMs(elapsed),
            movingMs = moving,
            currentPaceSecPerKm = if (speed >= MIN_PACE_SPEED_MPS) 1_000 / speed else null,
            averagePaceSecPerKm = if (distance >= MIN_AVERAGE_DISTANCE_M && moving > 0) moving / distance else null,
            currentSpeedMps = speed,
            averageSpeedMps = averageSpeed,
            maxSpeedMps = maxSpeed,
            calories = calories,
            heartRate = heartRate.takeIf { elapsed - heartRateAt in 0..HEART_RATE_STALE_MS },
            averageHeartRate = if (heartWeightMs > 0) (heartWeighted / heartWeightMs).roundToInt() else null,
            maxHeartRate = maxHeartRate.takeIf { it > 0 },
            elevationGainM = elevation.gainM,
            elevationLossM = elevation.lossM,
            altitudeM = elevation.altitudeM,
            steps = if (config.activity.isOnFoot) steps else null,
            cadence = cadence(elapsed),
            signal = signal,
            accuracyM = if (signal == SignalQuality.NONE) null else lastAccuracy,
            splits = splits.toList(),
            laps = laps.toList(),
            lapDistanceM = distance - lapStartDistance,
            lapMovingMs = moving - lapStartMoving,
            goalProgress = config.goal.progress(distance, moving, calories),
            position = current,
            bearingDeg = bearing,
        )
    }

    // endregion

    // region Crash recovery

    fun checkpoint(elapsed: Long, wall: Long): EngineCheckpoint {
        val here = lastRecorded ?: current
        return EngineCheckpoint(
            config = config,
            phase = phase,
            savedAtMs = wall,
            startedAtMs = startedAtMs,
            elapsedMs = elapsedMs(elapsed),
            movingMs = movingMs(elapsed),
            distanceM = distanceM,
            segment = segment,
            latitude = here?.latitude,
            longitude = here?.longitude,
            calories = calories,
            maxSpeedMps = maxSpeed,
            elevationGainM = elevation.gainM,
            elevationLossM = elevation.lossM,
            altitudeM = elevation.altitudeM,
            heartBeatsWeighted = heartWeighted,
            heartWeightMs = heartWeightMs,
            maxHeartRate = maxHeartRate,
            steps = steps,
            splits = splits.toList(),
            splitStartMovingMs = splitStartMoving,
            laps = laps.toList(),
            lapStartDistanceM = lapStartDistance,
            lapStartMovingMs = lapStartMoving,
            halfwayAnnounced = halfwayAnnounced,
            goalAnnounced = goalAnnounced,
        )
    }

    companion object {
        private const val NOT_MOVING = Long.MIN_VALUE
        private const val SIGNAL_LOST_MS = 12_000L
        private const val HEART_RATE_STALE_MS = 10_000L
        private const val CADENCE_WINDOW_MS = 12_000L
        private const val PACE_WINDOW_MS = 12_000L
        private const val SPEED_TIME_CONSTANT_S = 4.0
        private const val MIN_PACE_SPEED_MPS = 0.5
        private const val MIN_AVERAGE_DISTANCE_M = 10.0
        private const val MAX_JOINED_INTERRUPTION_MS = 10 * 60_000L
        private const val TURN_BACK_M = 1.5
        private const val NO_SPEED_CHORD_FACTOR = 1.5

        /**
         * Rebuilds an engine from its last checkpoint.
         *
         * With [keepRecording] the activity continues at once; the stretch that was missed is added when
         * the next fix proves the runner kept moving. Otherwise it comes back paused for them to decide.
         */
        fun restore(saved: EngineCheckpoint, elapsed: Long, wall: Long, keepRecording: Boolean): TrackingEngine {
            val engine = TrackingEngine(saved.config)
            val gap = max(0, wall - saved.savedAtMs)
            with(engine) {
                startedAtMs = saved.startedAtMs
                startElapsed = elapsed - saved.elapsedMs - gap
                watchSignalFrom = elapsed
                ignoreFixesBefore = elapsed - 3_000
                movingAccumulated = saved.movingMs
                distanceM = saved.distanceM
                cornersM = saved.distanceM
                movingAtLastUpdate = saved.movingMs
                segment = saved.segment
                calories = saved.calories
                maxSpeed = saved.maxSpeedMps
                elevation.restore(saved.elevationGainM, saved.elevationLossM, saved.altitudeM)
                heartWeighted = saved.heartBeatsWeighted
                heartWeightMs = saved.heartWeightMs
                maxHeartRate = saved.maxHeartRate
                steps = saved.steps
                splits += saved.splits
                splitStartMoving = saved.splitStartMovingMs
                splitGainStart = saved.elevationGainM
                laps += saved.laps
                lapStartDistance = saved.lapStartDistanceM
                lapStartMoving = saved.lapStartMovingMs
                halfwayAnnounced = saved.halfwayAnnounced
                goalAnnounced = saved.goalAnnounced
                val wasMoving = saved.phase == Phase.RECORDING || saved.phase == Phase.AUTO_PAUSED
                if (saved.latitude != null && saved.longitude != null) {
                    current = GeoPoint(saved.latitude, saved.longitude)
                    if (keepRecording && wasMoving) {
                        interruptedAt = Interruption(saved.latitude, saved.longitude, gap, elapsed)
                    }
                }
                if (keepRecording && wasMoving) {
                    phase = Phase.RECORDING
                    movingSince = elapsed
                } else {
                    phase = Phase.PAUSED
                }
            }
            return engine
        }
    }
}
