package com.imranrunner.app.health

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.RemoteException
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.DistanceRecord
import androidx.health.connect.client.records.ElevationGainedRecord
import androidx.health.connect.client.records.ExerciseRoute
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.health.connect.client.records.HeartRateRecord
import androidx.health.connect.client.records.Record
import androidx.health.connect.client.records.StepsRecord
import androidx.health.connect.client.records.TotalCaloriesBurnedRecord
import androidx.health.connect.client.records.metadata.Device
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.request.ReadRecordsRequest
import androidx.health.connect.client.time.TimeRangeFilter
import androidx.health.connect.client.units.Energy
import androidx.health.connect.client.units.Length
import com.imranrunner.app.model.Activity
import com.imranrunner.app.ui.screens.HealthStatus
import com.imranrunner.core.model.ActivityType
import com.imranrunner.core.model.TrackPoint
import java.io.IOException
import java.time.Instant
import java.time.ZoneOffset

/**
 * Android's shared health storage. Finished activities are written to it, and heart rate that a watch
 * has put there is read back for the minutes of the run. Both only after the person allowed it.
 */
class HealthConnectManager(private val context: Context) {
    val status: HealthStatus
        get() = when (HealthConnectClient.getSdkStatus(context)) {
            HealthConnectClient.SDK_AVAILABLE -> HealthStatus.AVAILABLE
            HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED -> HealthStatus.NEEDS_INSTALL
            else -> HealthStatus.NOT_SUPPORTED
        }

    private val client: HealthConnectClient? get() = if (status == HealthStatus.AVAILABLE) HealthConnectClient.getOrCreate(context) else null

    val writing = setOf(
        HealthPermission.getWritePermission(ExerciseSessionRecord::class),
        HealthPermission.PERMISSION_WRITE_EXERCISE_ROUTE,
        HealthPermission.getWritePermission(DistanceRecord::class),
        HealthPermission.getWritePermission(TotalCaloriesBurnedRecord::class),
        HealthPermission.getWritePermission(ElevationGainedRecord::class),
        HealthPermission.getWritePermission(StepsRecord::class),
        HealthPermission.getWritePermission(HeartRateRecord::class),
    )
    val readHeartRate = HealthPermission.getReadPermission(HeartRateRecord::class)
    val permissions = writing + readHeartRate

    fun requestContract() = PermissionController.createRequestPermissionResultContract()

    suspend fun granted(): Set<String> = guarded(emptySet()) { client?.permissionController?.getGrantedPermissions().orEmpty() }

    /** Enough to be useful: the activity itself can be written, or heart rate can be read. */
    suspend fun isConnected(): Boolean = granted().let { HealthPermission.getWritePermission(ExerciseSessionRecord::class) in it || readHeartRate in it }

    fun installIntent(): Intent = Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=com.google.android.apps.healthdata&url=healthconnect%3A%2F%2Fonboarding"))
        .setPackage("com.android.vending").putExtra("overlay", true).putExtra("callerId", context.packageName)

    /** Writes a saved activity. The same id is used every time, so saving it again replaces it. */
    suspend fun write(a: Activity, points: List<TrackPoint>): Boolean = guarded(false) {
        val c = client ?: return@guarded false
        val allowed = c.permissionController.getGrantedPermissions()
        val session = HealthPermission.getWritePermission(ExerciseSessionRecord::class)
        if (session !in allowed) return@guarded false
        val start = Instant.ofEpochMilli(a.startedAtMs)
        val end = Instant.ofEpochMilli(maxOf(a.endedAtMs, a.startedAtMs + 1_000))
        val zone = ZoneOffset.ofTotalSeconds(a.zoneOffsetSeconds)
        fun about(part: String) = Metadata.activelyRecorded(Device(type = Device.TYPE_PHONE), clientRecordId = "${a.uuid}-$part", clientRecordVersion = System.currentTimeMillis())
        fun may(permission: String) = permission in allowed

        val records = ArrayList<Record>()
        val inside = points.filter { it.timeMs >= start.toEpochMilli() && it.timeMs < end.toEpochMilli() }
        val route = if (may(HealthPermission.PERMISSION_WRITE_EXERCISE_ROUTE) && inside.size >= 2) {
            // Health Connect refuses two positions with the same time.
            ExerciseRoute(
                inside.distinctBy { it.timeMs }.sortedBy { it.timeMs }.map {
                    ExerciseRoute.Location(
                        Instant.ofEpochMilli(it.timeMs), it.latitude, it.longitude,
                        horizontalAccuracy = Length.meters(it.accuracyM.coerceAtLeast(0.0)),
                        altitude = it.altitudeM?.let(Length::meters),
                    )
                },
            )
        } else {
            null
        }
        records += ExerciseSessionRecord(
            startTime = start, startZoneOffset = zone, endTime = end, endZoneOffset = zone, metadata = about("session"),
            exerciseType = when (a.type) {
                ActivityType.RUN -> ExerciseSessionRecord.EXERCISE_TYPE_RUNNING
                ActivityType.WALK -> ExerciseSessionRecord.EXERCISE_TYPE_WALKING
                ActivityType.CYCLE -> ExerciseSessionRecord.EXERCISE_TYPE_BIKING
            },
            title = a.title, notes = a.notes.ifEmpty { null }, exerciseRoute = route,
        )
        if (may(HealthPermission.getWritePermission(DistanceRecord::class)) && a.distanceM > 0) records += DistanceRecord(start, zone, end, zone, Length.meters(a.distanceM), about("distance"))
        if (may(HealthPermission.getWritePermission(TotalCaloriesBurnedRecord::class)) && a.calories > 0) {
            records += TotalCaloriesBurnedRecord(start, zone, end, zone, Energy.kilocalories(a.calories), about("calories"))
        }
        if (may(HealthPermission.getWritePermission(ElevationGainedRecord::class)) && a.elevationGainM > 0) {
            records += ElevationGainedRecord(start, zone, end, zone, Length.meters(a.elevationGainM), about("elevation"))
        }
        val steps = a.steps ?: 0
        if (may(HealthPermission.getWritePermission(StepsRecord::class)) && steps > 0) records += StepsRecord(start, zone, end, zone, steps.toLong(), about("steps"))
        val beats = inside.mapNotNull { p -> p.heartRate?.let { HeartRateRecord.Sample(Instant.ofEpochMilli(p.timeMs), it.toLong()) } }.distinctBy { it.time }
        if (may(HealthPermission.getWritePermission(HeartRateRecord::class)) && beats.isNotEmpty()) records += HeartRateRecord(start, zone, end, zone, beats, about("heart"))
        c.insertRecords(records)
        true
    }

    /** Beats per minute with their time, from whatever device recorded them during the activity. */
    suspend fun heartRate(a: Activity): List<Pair<Long, Int>> = guarded(emptyList()) {
        val c = client ?: return@guarded emptyList()
        if (readHeartRate !in c.permissionController.getGrantedPermissions()) return@guarded emptyList()
        val out = ArrayList<Pair<Long, Int>>()
        var page: String? = null
        do {
            val answer = c.readRecords(
                ReadRecordsRequest(HeartRateRecord::class, TimeRangeFilter.between(Instant.ofEpochMilli(a.startedAtMs), Instant.ofEpochMilli(a.endedAtMs)), pageToken = page),
            )
            answer.records.forEach { r -> r.samples.forEach { out += it.time.toEpochMilli() to it.beatsPerMinute.toInt() } }
            page = answer.pageToken
        } while (page != null)
        out.filter { it.first in a.startedAtMs..a.endedAtMs && it.second in 25..250 }
    }

    /** Health Connect is a separate app that can be updating, missing or busy at any moment. */
    private suspend fun <T> guarded(otherwise: T, block: suspend () -> T): T = try {
        block()
    } catch (_: RemoteException) {
        otherwise
    } catch (_: IOException) {
        otherwise
    } catch (_: SecurityException) {
        otherwise
    } catch (_: IllegalStateException) {
        otherwise
    } catch (_: IllegalArgumentException) {
        otherwise
    }
}
