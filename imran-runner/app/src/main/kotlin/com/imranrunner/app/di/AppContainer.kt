package com.imranrunner.app.di

import android.content.Context
import com.imranrunner.app.audio.Haptics
import com.imranrunner.app.audio.MusicController
import com.imranrunner.app.audio.VoiceCoach
import com.imranrunner.app.data.ActivityRepository
import com.imranrunner.app.data.BackupManager
import com.imranrunner.app.data.PhotoStore
import com.imranrunner.app.data.SettingsRepository
import com.imranrunner.app.data.db.AppDatabase
import com.imranrunner.app.health.HealthConnectManager
import com.imranrunner.app.map.MapEngine
import com.imranrunner.app.map.MapPictures
import com.imranrunner.app.permissions.Permissions
import com.imranrunner.app.share.Sharing
import com.imranrunner.app.tracking.FusedLocationProvider
import com.imranrunner.app.tracking.GnssMonitor
import com.imranrunner.app.tracking.HeartRateMonitor
import com.imranrunner.app.tracking.LocationAccess
import com.imranrunner.app.tracking.LocationSource
import com.imranrunner.app.tracking.MotionSensors
import com.imranrunner.app.tracking.PlatformLocationProvider
import com.imranrunner.app.tracking.TrackingController
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.withContext

/** Everything that lives as long as the app, made on first use and wired by hand. */
class AppContainer(val context: Context) {
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    private val database by lazy { AppDatabase.open(context) }
    val settings by lazy { SettingsRepository(context, scope) }
    val activities by lazy { ActivityRepository(database.activities(), scope) }
    val photos by lazy { PhotoStore(context) }
    val backup by lazy { BackupManager(context, activities, settings, photos) }
    val sharing by lazy { Sharing(context) }
    val pictures by lazy { MapPictures(context) }
    val health by lazy { HealthConnectManager(context) }

    val access by lazy { LocationAccess(context) }
    val motion by lazy { MotionSensors(context) }
    val heart by lazy { HeartRateMonitor(context) }
    val coach by lazy { VoiceCoach(context) }
    val haptics by lazy { Haptics(context) }
    val music by lazy { MusicController(context) }
    val permissions by lazy { Permissions(context, access, motion) }
    val tracking by lazy {
        val source = LocationSource(FusedLocationProvider.createIfAvailable(context), PlatformLocationProvider(context))
        TrackingController(context, scope, activities, settings, source, access, GnssMonitor(context), motion, heart, coach, haptics)
    }

    /** Leaves nothing of the person behind on this phone. */
    suspend fun deleteEverything() {
        if (tracking.isRecording) tracking.discard()
        activities.deleteAll()
        settings.reset()
        photos.deleteExcept(null)
        pictures.clear()
        withContext(Dispatchers.IO) { java.io.File(context.cacheDir, "share").deleteRecursively() }
        withContext(Dispatchers.Main) {
            heart.disconnect()
            MapEngine.clearStoredMaps(context)
        }
    }
}
