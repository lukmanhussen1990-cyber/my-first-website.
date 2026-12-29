package com.imranrunner.app.tracking

import android.app.ForegroundServiceStartNotAllowedException
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.os.SystemClock
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import com.imranrunner.app.ImranRunnerApp
import com.imranrunner.app.notify.Notifications
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.LiveStats
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.conflate
import kotlinx.coroutines.launch

/**
 * Keeps the app alive while recording, with the screen off or another app in front. All the work is
 * done by [TrackingController]; this only shows the notification and passes its buttons on.
 */
class TrackingService : Service() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val app get() = (application as ImranRunnerApp).container
    private val unit get() = app.settings.user.value?.settings?.unit ?: UnitSystem.METRIC
    private var watching = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val controller = app.tracking
        if (!goForeground(controller.stats.value)) {
            if (!controller.isRecording) stopSelf()
            return START_NOT_STICKY
        }
        when (intent?.action) {
            ACTION_PAUSE -> controller.pause()
            ACTION_RESUME -> controller.resume()
            ACTION_LAP -> controller.lap()
            // Android restarted the service after killing the app: carry on where the last point was stored.
            null -> if (!controller.isRecording) scope.launch { recover(controller) }
        }
        if (controller.isRecording) watch(controller)
        return START_STICKY
    }

    private suspend fun recover(controller: TrackingController) {
        val interrupted = controller.interrupted()
        val access = LocationAccess(this)
        if (interrupted == null || access.problem() != null) {
            if (interrupted != null) Notifications.interrupted(this, interrupted.checkpoint)
            leave()
            return
        }
        controller.recover(interrupted, keepRecording = true)
        watch(controller)
    }

    private fun watch(controller: TrackingController) {
        if (watching) return
        watching = true
        scope.launch {
            var shown: LiveStats? = null
            var shownAt = 0L
            controller.stats.conflate().collect { s ->
                if (s == null) {
                    // The first value can still be null while the recording is being opened.
                    if (shown != null) leave()
                    return@collect
                }
                val now = SystemClock.elapsedRealtime()
                val changed = shown?.phase != s.phase || shown?.laps?.size != s.laps.size
                if (changed || now - shownAt >= REFRESH_MS) {
                    shown = s
                    shownAt = now
                    Notifications.updateTracking(this@TrackingService, s, unit)
                }
            }
        }
    }

    private fun goForeground(stats: LiveStats?): Boolean = try {
        ServiceCompat.startForeground(this, Notifications.TRACKING_ID, Notifications.tracking(this, stats ?: LiveStats(), unit), if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION else 0)
        true
    } catch (e: IllegalStateException) {
        // Android 12 and later refuse this when the app is in the background and was not started by the person.
        if (Build.VERSION.SDK_INT >= 31 && e !is ForegroundServiceStartNotAllowedException) throw e
        notifyInterrupted()
        false
    } catch (_: SecurityException) {
        notifyInterrupted()
        false
    }

    private fun notifyInterrupted() {
        if (!app.tracking.isRecording) app.scope.launch { app.tracking.interrupted()?.let { Notifications.interrupted(this@TrackingService, it.checkpoint) } }
    }

    private fun leave() {
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    companion object {
        const val ACTION_START = "com.imranrunner.app.START"
        const val ACTION_PAUSE = "com.imranrunner.app.PAUSE"
        const val ACTION_RESUME = "com.imranrunner.app.RESUME"
        const val ACTION_LAP = "com.imranrunner.app.LAP"
        private const val REFRESH_MS = 3_000L

        /** Call while the app is on screen, right after recording has begun. */
        fun start(context: Context) = ContextCompat.startForegroundService(context, Intent(context, TrackingService::class.java).setAction(ACTION_START))
    }
}
