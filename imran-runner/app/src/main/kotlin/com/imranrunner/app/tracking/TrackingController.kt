package com.imranrunner.app.tracking

import android.annotation.SuppressLint
import android.content.Context
import android.database.SQLException
import android.location.Location
import android.os.Handler
import android.os.HandlerThread
import android.os.PowerManager
import android.os.SystemClock
import androidx.compose.runtime.Immutable
import com.imranrunner.app.audio.Haptics
import com.imranrunner.app.audio.VoiceCoach
import com.imranrunner.app.data.ActivityRepository
import com.imranrunner.app.data.Interrupted
import com.imranrunner.app.data.SettingsRepository
import com.imranrunner.app.model.Activity
import com.imranrunner.app.model.AppSettings
import com.imranrunner.app.model.GpsProblem
import com.imranrunner.app.model.GpsStatus
import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.tracking.AccuracyMode
import com.imranrunner.core.tracking.EngineConfig
import com.imranrunner.core.tracking.EngineEvent
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.tracking.Phase
import com.imranrunner.core.tracking.SignalQuality
import com.imranrunner.core.tracking.TrackingEngine
import com.imranrunner.core.voice.CoachPhrases
import com.imranrunner.core.voice.CoachScheduler
import java.time.LocalDate
import kotlin.math.min
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.android.asCoroutineDispatcher
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/** Where the phone is, for the marker on the map. */
@Immutable
data class LivePosition(val point: GeoPoint, val accuracyM: Double, val bearingDeg: Double?)

/** The recorded line in short pieces, so that adding a metre never touches the rest of a long run. */
@Immutable
class LiveRoute(val pieces: List<List<GeoPoint>> = emptyList(), val tip: List<GeoPoint> = emptyList(), private val segment: Int = -1) {
    val isEmpty: Boolean get() = pieces.isEmpty() && tip.isEmpty()
    val start: GeoPoint? get() = (pieces.firstOrNull() ?: tip).firstOrNull()
    val end: GeoPoint? get() = tip.lastOrNull() ?: pieces.lastOrNull()?.lastOrNull()

    fun plus(p: TrackPoint): LiveRoute {
        val at = GeoPoint(p.latitude, p.longitude)
        return when {
            p.segment != segment -> LiveRoute(if (tip.isEmpty()) pieces else pieces + listOf(tip), listOf(at), p.segment)
            // The next piece starts where this one ends, so no gap can appear between them.
            tip.size >= PIECE -> LiveRoute(pieces + listOf(tip + at), listOf(at), segment)
            else -> LiveRoute(pieces, tip + at, segment)
        }
    }

    companion object {
        private const val PIECE = 100
        fun of(points: List<TrackPoint>): LiveRoute = points.fold(LiveRoute()) { r, p -> r.plus(p) }
    }
}

/**
 * Owns the recording. Sensors, engine and timer live on one background thread; screens and the
 * notification only read the flows and send commands.
 */
class TrackingController(
    private val context: Context,
    private val scope: CoroutineScope,
    private val activities: ActivityRepository,
    private val settings: SettingsRepository,
    private val source: LocationSource,
    private val access: LocationAccess,
    private val gnss: GnssMonitor,
    private val motion: MotionSensors,
    private val heart: HeartRateMonitor,
    private val coach: VoiceCoach,
    private val haptics: Haptics,
) {
    private val thread = HandlerThread("tracking").apply { start() }
    private val handler = Handler(thread.looper)
    private val dispatcher = handler.asCoroutineDispatcher()

    private val _stats = MutableStateFlow<LiveStats?>(null)
    /** Null when nothing is being recorded. */
    val stats: StateFlow<LiveStats?> = _stats.asStateFlow()
    private val _route = MutableStateFlow(LiveRoute())
    val route: StateFlow<LiveRoute> = _route.asStateFlow()
    private val _position = MutableStateFlow<LivePosition?>(null)
    val position: StateFlow<LivePosition?> = _position.asStateFlow()
    private val _gps = MutableStateFlow(GpsStatus())
    val gps: StateFlow<GpsStatus> = _gps.asStateFlow()
    private val _storageProblem = MutableStateFlow(false)
    /** True while recorded points cannot be written, which almost always means the phone is full. */
    val storageProblem: StateFlow<Boolean> = _storageProblem.asStateFlow()

    // Everything below belongs to the tracking thread.
    private var engine: TrackingEngine? = null
    private var activityId = 0L
    private var nextSeq = 0
    private val pending = ArrayList<TrackPoint>()
    private var writing = false
    private var lastWrite = 0L
    private var scheduler: CoachScheduler? = null
    private var phrases: CoachPhrases? = null
    private var user = AppSettings()

    private var watchers = 0
    private val altitude = AltitudeReference()
    private var lastFixAt = 0L
    private var lastAccuracy: Double? = null
    private var searchingSince = 0L
    private var pausedSince = 0L
    private var hadProblem = false
    /** True while an activity is being opened, so a second tap cannot open another. */
    private var opening = false
    private val writeLock = Mutex()
    /** Guarded by [writeLock]: a write that was queued before the end must not reopen the recording. */
    private var closedId = 0L

    @SuppressLint("WakelockTimeout")
    private val wakeLock = context.getSystemService(PowerManager::class.java).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "ImranRunner:recording").apply { setReferenceCounted(false) }

    init {
        scope.launch(dispatcher) {
            settings.settings.collect { s ->
                val coachChanged = s.coach != user.coach
                val sensorChanged = s.heartSensor != user.heartSensor
                user = s
                engine?.let { e -> if (coachChanged) prepareCoach(e) }
                if (sensorChanged) updateSensors()
            }
        }
    }

    // region What screens need before a run

    /** A visible map or signal display keeps the receiver on, also when nothing is recorded. */
    fun watch(on: Boolean) = onThread {
        watchers = (watchers + if (on) 1 else -1).coerceAtLeast(0)
        if (on && watchers == 1 && engine == null && user.coach.enabled) coach.prepare()
        updateSensors()
    }

    /** After a permission was given or location was switched on. */
    fun accessChanged() = onThread {
        // Asked on every return to the app; an undisturbed recording must not lose its signal for it.
        if (access.problem() != knownProblem) source.stop()
        updateSensors()
    }

    private var knownProblem: GpsProblem? = null

    private val active: Boolean get() = engine?.phase?.isActive == true

    private fun updateSensors() {
        val problem = access.problem()
        knownProblem = problem
        val idlePause = engine?.phase == Phase.PAUSED && watchers == 0 && pausedSince > 0 && now() - pausedSince > PAUSED_GPS_OFF_MS
        val wanted = (watchers > 0 || active) && problem == null && !idlePause
        if (wanted) {
            if (!source.isRunning) {
                searchingSince = now()
                lastFixAt = 0
                lastAccuracy = null
            }
            // While choosing a goal a fast, precise fix matters more than the battery.
            source.start(if (active) engine!!.config.accuracy else AccuracyMode.HIGH, thread.looper, ::onLocations)
            gnss.start(handler)
        } else {
            source.stop()
            gnss.stop()
        }
        val sensor = user.heartSensor
        if ((watchers > 0 || active) && sensor != null) heart.connect(sensor) else if (heart.state.value.sensor != null && !sensorScreen) heart.disconnect()
        handler.removeCallbacks(ticker)
        if (watchers > 0 || active) handler.post(ticker) else _gps.value = GpsStatus(problem)
    }

    /** The sensors page keeps its own connection while it is open. */
    @Volatile
    var sensorScreen = false

    // endregion

    // region Commands

    /** Starts recording. The screen has finished its countdown when it calls this. */
    suspend fun start(type: ActivityType, goal: RunGoal): Boolean = withContext(dispatcher) {
        if (engine != null || opening) return@withContext false
        opening = true
        val data = settings.current()
        user = data.settings
        val e = TrackingEngine(EngineConfig(type, user.unit, goal, data.profile.body(LocalDate.now().year), user.accuracy, user.autoPause))
        e.start(now(), System.currentTimeMillis())
        val checkpoint = e.checkpoint(now(), System.currentTimeMillis())
        nextSeq = 0
        pending.clear()
        _route.value = LiveRoute()
        altitude.reset()
        try {
            // An older recording that was cut off and never decided on is kept as a finished draft.
            activities.interrupted()?.let { finishInterrupted(it) }
            activityId = withContext(Dispatchers.IO) { activities.begin(e.config, checkpoint) }
        } catch (_: SQLException) {
            _storageProblem.value = true
            return@withContext false
        } finally {
            opening = false
        }
        engine = e
        open(e)
        if (user.vibrateButtons) haptics.start()
        event { started(type, goal) }
        true
    }

    fun pause() = command { e ->
        if (e.phase == Phase.PAUSED) return@command
        e.pause(now())
        pausedSince = now()
        if (user.vibrateButtons) haptics.pause()
        event { paused() }
        write(force = true)
    }

    fun resume() = command { e ->
        if (e.phase != Phase.PAUSED) return@command
        pausedSince = 0
        e.resume(now())
        updateSensors()
        if (user.vibrateButtons) haptics.resume()
        event { resumed() }
    }

    fun lap() = command { e -> e.lap(now()) }

    /** Ends the recording and returns the finished activity, still unsaved. */
    suspend fun finish(): Activity? = withContext(dispatcher) {
        val e = engine ?: return@withContext null
        e.finish(now())
        handle(e.drainEvents())
        val stats = e.snapshot(now())
        val id = activityId
        val ended = System.currentTimeMillis()
        // Everything not yet confirmed is written once more under the same numbers, so nothing is lost or doubled.
        val last = pending.toList()
        val from = nextSeq
        val checkpoint = e.checkpoint(now(), ended)
        val done = try {
            withContext(Dispatchers.IO) {
                writeLock.withLock {
                    if (last.isNotEmpty()) activities.append(id, from, last, checkpoint)
                    activities.finish(id, stats, ended).also { closedId = id }
                }
            }
        } catch (_: SQLException) {
            _storageProblem.value = true
            return@withContext null
        }
        if (user.coach.enabled && user.coach.sayEvents) phrases?.let { coach.say(it.finished(stats), user.coach.speechRate) }
        close()
        done
    }

    suspend fun discard() = withContext(dispatcher) {
        val id = activityId
        if (engine == null) return@withContext
        close()
        withContext(Dispatchers.IO) {
            writeLock.withLock {
                closedId = id
                activities.delete(id)
            }
        }
    }

    // endregion

    // region Recovery

    val isRecording: Boolean get() = _stats.value != null

    suspend fun interrupted(): Interrupted? = if (isRecording) null else withContext(Dispatchers.IO) { activities.interrupted() }

    /** Carries on with a recording that was cut off. With [keepRecording] it never stopped for the runner. */
    suspend fun recover(from: Interrupted, keepRecording: Boolean): Boolean = withContext(dispatcher) {
        if (engine != null || opening) return@withContext false
        opening = true
        val points = try {
            user = settings.settings.first()
            withContext(Dispatchers.IO) { activities.points(from.activityId) }
        } finally {
            opening = false
        }
        val e = TrackingEngine.restore(from.checkpoint, now(), System.currentTimeMillis(), keepRecording)
        engine = e
        activityId = from.activityId
        nextSeq = points.size
        pending.clear()
        _route.value = LiveRoute.of(points)
        altitude.reset()
        pausedSince = if (e.phase == Phase.PAUSED) now() else 0
        open(e)
        true
    }

    /** Ends an interrupted recording at the moment it was cut off. */
    suspend fun finishInterrupted(from: Interrupted): Activity? = withContext(Dispatchers.IO) {
        val c = from.checkpoint
        // Restored as if the interruption had lasted no time at all, so nothing is added to the clock.
        val e = TrackingEngine.restore(c, 1_000_000_000, c.savedAtMs, keepRecording = false)
        e.finish(1_000_000_000)
        activities.finish(from.activityId, e.snapshot(1_000_000_000), c.savedAtMs)
    }

    suspend fun discardInterrupted(from: Interrupted) = withContext(Dispatchers.IO) { activities.delete(from.activityId) }

    // endregion

    // region Recording

    private fun open(e: TrackingEngine) {
        lastWrite = now()
        prepareCoach(e)
        updateWakeLock()
        updateSensors()
        motion.start(
            handler,
            onSteps = { count, at -> engine?.onSteps(count, at) },
            onPressure = { pressure, at -> engine?.onPressure(pressure, at) },
        )
        if (motion.canCountSteps) e.onSteps(0, now())
        heart.setListener { bpm, at -> onThread { engine?.onHeartRate(bpm, at) } }
        publish()
    }

    private fun close() {
        engine = null
        motion.stop()
        heart.setListener(null)
        pending.clear()
        scheduler = null
        phrases = null
        pausedSince = 0
        _stats.value = null
        _route.value = LiveRoute()
        _storageProblem.value = false
        updateWakeLock()
        updateSensors()
    }

    private fun prepareCoach(e: TrackingEngine) {
        val at = e.snapshot(now())
        scheduler = CoachScheduler(user.coach, e.config.unit, at.distanceM, at.movingMs)
        phrases = CoachPhrases(user.coach, e.config.unit)
        if (user.coach.enabled) coach.prepare()
    }

    /**
     * With the screen off Android would put the processor to sleep between fixes. Battery saver allows
     * that on purpose: its fixes are collected by the GPS chip and handed over together.
     */
    @SuppressLint("WakelockTimeout")
    private fun updateWakeLock() {
        val e = engine
        val needed = e != null && e.phase.isActive && e.phase != Phase.PAUSED && e.config.accuracy != AccuracyMode.BATTERY_SAVER
        if (needed && !wakeLock.isHeld) wakeLock.acquire() else if (!needed && wakeLock.isHeld) wakeLock.release()
    }

    private fun onLocations(fixes: List<Location>) {
        for (fix in fixes) {
            val sample = fix.toSample(altitude.altitude(fix, gnss.geoidM))
            lastFixAt = sample.elapsedMs
            lastAccuracy = sample.accuracyM
            engine?.onLocation(sample)
        }
        val e = engine
        if (e != null) {
            publish()
        } else {
            val last = fixes.last()
            _position.value = LivePosition(GeoPoint(last.latitude, last.longitude), last.accuracy.toDouble(), if (last.hasBearing() && last.speed > 0.7f) last.bearing.toDouble() else null)
        }
    }

    private val ticker = object : Runnable {
        override fun run() {
            val problem = access.problem()
            if ((problem != null) != hadProblem) {
                hadProblem = problem != null
                if (problem == null) updateSensors() else source.stop()
            }
            source.checkAlive(gnss.satellitesUsed)
            publishGps()
            val e = engine
            if (e != null) {
                e.tick(now())
                publish()
                write()
                if (e.phase == Phase.PAUSED && watchers == 0 && source.isRunning && now() - pausedSince > PAUSED_GPS_OFF_MS) source.stop()
            }
            handler.removeCallbacks(this)
            if (watchers > 0 || active) handler.postDelayed(this, untilNextSecond(e))
        }
    }

    /** Ticks land just after the recording's own full seconds, so the clock on screen never skips one. */
    private fun untilNextSecond(e: TrackingEngine?): Long {
        val s = e?.snapshot(now()) ?: return 1_000
        val shown = if (s.phase == Phase.RECORDING) s.movingMs else s.elapsedMs
        return (1_000 - shown % 1_000 + 15).coerceIn(200, 1_100)
    }

    private fun publishGps() {
        val problem = access.problem()
        val patience = if (engine != null && active) engine!!.config.accuracy.let { it.intervalMs + it.maxBatchDelayMs } else 1_000
        val fresh = lastFixAt > 0 && now() - lastFixAt < 9_000 + patience
        if (fresh) searchingSince = now()
        _gps.value = GpsStatus(
            problem = problem,
            signal = if (fresh && problem == null) SignalQuality.fromAccuracy(lastAccuracy) else SignalQuality.NONE,
            accuracyM = lastAccuracy.takeIf { fresh && problem == null },
            satellitesUsed = gnss.satellitesUsed,
            satellitesInView = gnss.satellitesInView,
            searchingMs = if (fresh || problem != null) 0 else now() - searchingSince,
        )
        if (!fresh && engine == null) _position.value = null
    }

    private fun publish() {
        val e = engine ?: return
        handle(e.drainEvents())
        val s = e.snapshot(now())
        _stats.value = s
        s.position?.let { _position.value = LivePosition(it, s.accuracyM ?: lastAccuracy ?: 0.0, s.bearingDeg) }
        val p = phrases
        if (scheduler?.isDue(s) == true && p != null) coach.say(p.progress(s), user.coach.speechRate)
        updateWakeLock()
    }

    private fun handle(events: List<EngineEvent>) {
        var line = _route.value
        for (event in events) {
            when (event) {
                is EngineEvent.PointRecorded -> {
                    pending += event.point
                    line = line.plus(event.point)
                }
                is EngineEvent.SplitCompleted -> if (user.vibrateSplits) haptics.split()
                is EngineEvent.LapCompleted -> {
                    if (user.vibrateButtons) haptics.lap()
                    event { lap(event.lap.index, event.lap.distanceM, event.lap.movingMs) }
                }
                EngineEvent.AutoPaused -> {
                    if (user.vibrateButtons) haptics.pause()
                    event { autoPaused() }
                }
                EngineEvent.AutoResumed -> {
                    if (user.vibrateButtons) haptics.resume()
                    event { resumed() }
                }
                EngineEvent.GoalHalfway -> engine?.let { e -> event { halfway(e.config.goal) } }
                EngineEvent.GoalReached -> engine?.let { e ->
                    haptics.goal()
                    event { goalReached(e.config.goal, e.snapshot(now())) }
                }
                EngineEvent.SignalLost -> {
                    if (user.vibrateButtons) haptics.warning()
                    event { signalLost() }
                }
                EngineEvent.SignalRegained -> event { signalRegained() }
            }
        }
        if (line !== _route.value) _route.value = line
    }

    private inline fun event(words: CoachPhrases.() -> String) {
        if (user.coach.enabled && user.coach.sayEvents) phrases?.let { coach.say(it.words(), user.coach.speechRate) }
    }

    /** Every few seconds the new points and the engine's state are stored together. */
    private fun write(force: Boolean = false) {
        val e = engine ?: return
        if (writing || (!force && now() - lastWrite < WRITE_EVERY_MS)) return
        writing = true
        lastWrite = now()
        val batch = pending.toList()
        val id = activityId
        val from = nextSeq
        val checkpoint = e.checkpoint(now(), System.currentTimeMillis())
        scope.launch(Dispatchers.IO) {
            val stored = writeLock.withLock {
                try {
                    if (closedId != id) activities.append(id, from, batch, checkpoint)
                    true
                } catch (_: SQLException) {
                    false
                }
            }
            withContext(dispatcher) {
                writing = false
                // Points that could not be written stay in memory and are tried again with the next ones.
                if (engine != null && id == activityId) {
                    if (stored) {
                        pending.subList(0, min(batch.size, pending.size)).clear()
                        nextSeq = from + batch.size
                    }
                    _storageProblem.value = !stored
                }
            }
        }
    }

    // endregion

    private fun command(block: (TrackingEngine) -> Unit) = onThread {
        val e = engine ?: return@onThread
        block(e)
        publish()
        updateSensors()
    }

    private fun onThread(block: () -> Unit) { handler.post(block) }
    private fun now() = SystemClock.elapsedRealtime()

    private companion object {
        const val WRITE_EVERY_MS = 5_000L
        /** A long coffee stop does not need GPS; resuming switches it back on. */
        const val PAUSED_GPS_OFF_MS = 3 * 60_000L
    }
}
