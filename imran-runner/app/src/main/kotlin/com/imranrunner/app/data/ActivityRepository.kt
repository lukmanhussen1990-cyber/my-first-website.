package com.imranrunner.app.data

import com.imranrunner.app.data.db.ActivityDao
import com.imranrunner.app.data.db.ActivityEntity
import com.imranrunner.app.data.db.ActivityStatus
import com.imranrunner.app.data.db.SessionEntity
import com.imranrunner.app.data.db.TrackPointEntity
import com.imranrunner.app.model.Activity
import com.imranrunner.app.ui.components.RouteShape
import com.imranrunner.core.analysis.Achievement
import com.imranrunner.core.analysis.AchievementEvaluator
import com.imranrunner.core.analysis.AchievementState
import com.imranrunner.core.analysis.PersonalBests
import com.imranrunner.core.analysis.RecordImprovement
import com.imranrunner.core.analysis.RunAnalysis
import com.imranrunner.core.export.BackupActivity
import com.imranrunner.core.export.BackupTrack
import com.imranrunner.core.format.Formats
import com.imranrunner.core.geo.GeoPoint
import com.imranrunner.core.geo.Geodesy
import com.imranrunner.core.geo.PathSimplifier
import com.imranrunner.core.geo.PolylineCodec
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.GoalType
import com.imranrunner.core.model.Lap
import com.imranrunner.core.model.RecordDistance
import com.imranrunner.core.model.RunGoal
import com.imranrunner.core.model.RunRecord
import com.imranrunner.core.model.TrackPoint
import com.imranrunner.core.tracking.EngineCheckpoint
import com.imranrunner.core.tracking.EngineConfig
import com.imranrunner.core.tracking.LiveStats
import java.time.Instant
import java.time.ZoneId
import java.util.UUID
import kotlin.math.abs
import kotlin.math.roundToInt
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.withContext
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.builtins.MapSerializer
import kotlinx.serialization.builtins.serializer
import kotlinx.serialization.json.Json

/** What one activity earned. */
data class Rewards(val records: List<RecordImprovement> = emptyList(), val achievements: List<Achievement> = emptyList())

/** An activity that was cut off by a crash, a flat battery or the system. */
data class Interrupted(val activityId: Long, val checkpoint: EngineCheckpoint)

/** The single source of every finished activity. All statistics in the app are computed from [all]. */
class ActivityRepository(private val dao: ActivityDao, scope: CoroutineScope) {
    // Turning a stored row into an activity decodes its route, so unchanged rows are reused.
    private var known = emptyMap<Long, Pair<ActivityEntity, Activity>>()

    /** Newest first, unsaved drafts included. Null until read. */
    val everything: StateFlow<List<Activity>?> = dao.observeFinished()
        .map { rows ->
            val next = rows.associate { row -> row.id to (known[row.id]?.takeIf { it.first == row } ?: (row to row.toActivity())) }
            known = next
            rows.map { next.getValue(it.id).second }
        }
        .flowOn(Dispatchers.Default)
        .stateIn(scope, SharingStarted.Eagerly, null)

    /** Newest first. Only what the runner chose to save counts towards anything. */
    val all: Flow<List<Activity>> = everything.filterNotNull().map { list -> list.filter { it.saved } }

    suspend fun current(): List<Activity> = all.first()
    suspend fun get(id: Long): Activity? = dao.get(id)?.takeIf { it.status != ActivityStatus.RECORDING }?.toActivity()
    suspend fun points(id: Long): List<TrackPoint> = withContext(Dispatchers.IO) { dao.points(id).map { it.toPoint() } }
    suspend fun ids(): List<Long> = dao.finishedIds()

    // region Recording

    suspend fun begin(config: EngineConfig, checkpoint: EngineCheckpoint): Long {
        val zone = ZoneId.systemDefault().rules.getOffset(Instant.ofEpochMilli(checkpoint.startedAtMs))
        return dao.begin(
            ActivityEntity(
                uuid = UUID.randomUUID().toString(),
                status = ActivityStatus.RECORDING,
                type = config.activity.name,
                title = Formats.defaultTitle(config.activity, Instant.ofEpochMilli(checkpoint.startedAtMs).atOffset(zone).toLocalDateTime()),
                notes = "",
                startedAtMs = checkpoint.startedAtMs,
                endedAtMs = checkpoint.startedAtMs,
                zoneOffsetSeconds = zone.totalSeconds,
                goalType = config.goal.type.name,
                goalValue = config.goal.value,
            ),
        ) { id -> session(id, checkpoint) }
    }

    suspend fun append(id: Long, firstSeq: Int, points: List<TrackPoint>, checkpoint: EngineCheckpoint) =
        dao.append(points.mapIndexed { i, p -> TrackPointEntity.of(id, firstSeq + i, p) }, session(id, checkpoint))

    /** Closes the recording. It stays a draft until the runner presses SAVE RUN. */
    suspend fun finish(id: Long, stats: LiveStats, endedAtMs: Long): Activity? = withContext(Dispatchers.Default) {
        val row = dao.get(id) ?: return@withContext null
        val points = dao.points(id).map { it.toPoint() }
        val done = row.copy(
            status = ActivityStatus.DRAFT,
            endedAtMs = endedAtMs,
            distanceM = stats.distanceM,
            movingMs = stats.movingMs,
            elapsedMs = stats.elapsedMs,
            calories = stats.calories,
            elevationGainM = stats.elevationGainM,
            elevationLossM = stats.elevationLossM,
            maxSpeedMps = stats.maxSpeedMps,
            averageHeartRate = stats.averageHeartRate,
            maxHeartRate = stats.maxHeartRate,
            steps = stats.steps,
            laps = json.encodeToString(lapList, stats.laps),
            route = preview(points),
            bestEfforts = efforts(row.type, points),
        )
        dao.finish(done)
        done.toActivity()
    }

    suspend fun interrupted(): Interrupted? {
        val s = dao.session() ?: return null
        val checkpoint = try {
            json.decodeFromString(EngineCheckpoint.serializer(), s.checkpoint)
        } catch (_: IllegalArgumentException) {
            // Written by a version that no longer exists. The points are safe, but it cannot carry on.
            dao.clearSession()
            return null
        }
        return Interrupted(s.activityId, checkpoint)
    }

    /** Removes an activity, whether it is being recorded or finished. */
    suspend fun delete(id: Long) = dao.delete(id)
    suspend fun deleteAll() = dao.deleteAll()

    private fun session(id: Long, checkpoint: EngineCheckpoint) =
        SessionEntity(activityId = id, checkpoint = json.encodeToString(EngineCheckpoint.serializer(), checkpoint), savedAtMs = checkpoint.savedAtMs)

    // endregion

    // region Changes

    /** Saves a draft and returns what it earned, which is worked out against everything saved before. */
    suspend fun save(id: Long): Rewards {
        val before = AchievementEvaluator.evaluate(current().map { it.record })
        if (dao.markSaved(id) == 0) return Rewards()
        val saved = get(id) ?: return Rewards()
        val records = current().filter { it.id != id }.map { it.record } + saved.record
        val after = AchievementEvaluator.evaluate(records)
        return Rewards(recordsOf(saved, records - saved.record), newly(before, after))
    }

    private fun newly(before: List<AchievementState>, after: List<AchievementState>): List<Achievement> {
        val had = before.associate { it.achievement to it.timesEarned }
        return after.filter { it.timesEarned > (had[it.achievement] ?: 0) }.map { it.achievement }
    }

    private fun recordsOf(a: Activity, others: List<RunRecord>): List<RecordImprovement> =
        PersonalBests.of(others.filter { it.startedAtMs < a.startedAtMs }).improvementsBy(a.record)

    /** What [activity] achieved at the time, for looking back at it later. */
    fun rewards(activity: Activity, saved: List<Activity>): Rewards {
        val others = saved.filter { it.id != activity.id }.map { it.record }
        val states = AchievementEvaluator.evaluate(others + activity.record)
        return Rewards(recordsOf(activity, others), states.filter { it.runId == activity.id }.map { it.achievement })
    }

    suspend fun edit(id: Long, title: String, notes: String, type: ActivityType) {
        val row = dao.get(id) ?: return
        dao.edit(id, title.trim().ifEmpty { row.title }, notes.trim(), type.name)
        // Records belong to runs only, so they appear or disappear with the kind of activity.
        if (type.name != row.type) dao.get(id)?.let { dao.update(it.copy(bestEfforts = efforts(type.name, points(id)))) }
    }

    /** Heart rate that a watch delivered through Health Connect after the run. */
    suspend fun addHeartRate(id: Long, samples: List<Pair<Long, Int>>) {
        if (samples.isEmpty()) return
        val row = dao.get(id) ?: return
        if (row.averageHeartRate != null) return
        val sorted = samples.sortedBy { it.first }
        dao.setHeartRate(id, sorted.map { it.second }.average().roundToInt(), sorted.maxOf { it.second })
        val times = LongArray(sorted.size) { sorted[it].first }
        val points = dao.points(id).map { p ->
            val at = times.binarySearch(p.timeMs).let { if (it >= 0) it else -it - 1 }
            val near = listOfNotNull(sorted.getOrNull(at - 1), sorted.getOrNull(at)).minByOrNull { abs(it.first - p.timeMs) }
            if (near != null && abs(near.first - p.timeMs) <= 30_000) p.copy(heartRate = near.second) else p
        }
        points.chunked(500).forEach { dao.insertPoints(it) }
    }

    // endregion

    // region Backup

    suspend fun uuids(): Set<String> = dao.uuids().toSet()

    suspend fun export(id: Long): BackupActivity? {
        val a = get(id)?.takeIf { it.saved } ?: return null
        return BackupActivity(
            a.uuid, a.type, a.title, a.notes, a.startedAtMs, a.endedAtMs, a.zoneOffsetSeconds, a.distanceM, a.movingMs, a.elapsedMs, a.calories, a.elevationGainM, a.elevationLossM,
            a.maxSpeedMps, a.averageHeartRate, a.maxHeartRate, a.steps, a.goal, a.laps, BackupTrack.of(points(id)),
        )
    }

    /** Adds an activity from a backup. Everything in it is checked, because the file may be damaged or edited. */
    suspend fun import(b: BackupActivity) {
        val points = b.track.toPoints()
        fun number(v: Double, max: Double) = require(v.isFinite() && v in 0.0..max) { "Impossible value in the backup" }
        number(b.distanceM, 2e6); number(b.calories, 1e6); number(b.elevationGainM, 1e5); number(b.elevationLossM, 1e5); number(b.maxSpeedMps, 100.0)
        require(b.uuid.length in 1..64 && b.startedAtMs in 1..4_102_444_800_000 && b.movingMs in 0..b.elapsedMs.coerceAtLeast(0) && b.elapsedMs <= 10 * 86_400_000L) { "Impossible time in the backup" }
        require(abs(b.zoneOffsetSeconds) <= 18 * 3_600) { "Impossible time zone in the backup" }
        require(points.all { Geodesy.isValid(it.latitude, it.longitude) }) { "Impossible position in the backup" }
        dao.restore(
            ActivityEntity(
                uuid = b.uuid, status = ActivityStatus.SAVED, type = b.type.name, title = b.title.take(MAX_TITLE), notes = b.notes.take(MAX_NOTES), startedAtMs = b.startedAtMs, endedAtMs = b.endedAtMs,
                zoneOffsetSeconds = b.zoneOffsetSeconds, distanceM = b.distanceM, movingMs = b.movingMs, elapsedMs = b.elapsedMs, calories = b.calories, elevationGainM = b.elevationGainM,
                elevationLossM = b.elevationLossM, maxSpeedMps = b.maxSpeedMps, averageHeartRate = b.averageHeartRate, maxHeartRate = b.maxHeartRate, steps = b.steps, goalType = b.goal.type.name,
                goalValue = b.goal.value, laps = json.encodeToString(lapList, b.laps), route = preview(points), bestEfforts = efforts(b.type.name, points),
            ),
        ) { id -> points.mapIndexed { i, p -> TrackPointEntity.of(id, i, p) } }
    }

    // endregion

    private fun ActivityEntity.toActivity() = Activity(
        id = id,
        uuid = uuid,
        type = ActivityType.entries.firstOrNull { it.name == type } ?: ActivityType.RUN,
        title = title,
        notes = notes,
        startedAtMs = startedAtMs,
        endedAtMs = endedAtMs,
        zoneOffsetSeconds = zoneOffsetSeconds,
        distanceM = distanceM,
        movingMs = movingMs,
        elapsedMs = elapsedMs,
        calories = calories,
        elevationGainM = elevationGainM,
        elevationLossM = elevationLossM,
        maxSpeedMps = maxSpeedMps,
        averageHeartRate = averageHeartRate,
        maxHeartRate = maxHeartRate,
        steps = steps,
        goal = RunGoal(GoalType.entries.firstOrNull { it.name == goalType } ?: GoalType.OPEN, goalValue),
        laps = json.decodeFromString(lapList, laps),
        route = RouteShape.decode(route),
        bestEfforts = json.decodeFromString(effortMap, bestEfforts).mapNotNull { (k, v) -> RecordDistance.entries.firstOrNull { it.name == k }?.let { it to v } }.toMap(),
        saved = status == ActivityStatus.SAVED,
    )

    companion object {
        const val MAX_TITLE = 60
        const val MAX_NOTES = 2_000
        private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }
        private val lapList = ListSerializer(Lap.serializer())
        private val effortMap = MapSerializer(String.serializer(), Long.serializer())

        private fun efforts(type: String, points: List<TrackPoint>): String {
            val found = if (type == ActivityType.RUN.name) RunAnalysis.bestEfforts(points) else emptyMap()
            return json.encodeToString(effortMap, found.mapKeys { it.key.name })
        }

        /** Two metres are invisible in a small picture, so the line needs only its real corners. */
        fun preview(points: List<TrackPoint>): String = PolylineCodec.encodeSegments(segments(points).map { PathSimplifier.simplify(it, 2.0) })

        fun segments(points: List<TrackPoint>): List<List<GeoPoint>> {
            val out = ArrayList<List<GeoPoint>>()
            var from = 0
            for (i in 1..points.size) {
                if (i == points.size || points[i].segment != points[from].segment) {
                    if (i > from) out += points.subList(from, i).map { GeoPoint(it.latitude, it.longitude) }
                    from = i
                }
            }
            return out
        }
    }
}
