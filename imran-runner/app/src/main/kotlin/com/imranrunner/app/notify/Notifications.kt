package com.imranrunner.app.notify

import android.Manifest
import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import com.imranrunner.app.MainActivity
import com.imranrunner.app.R
import com.imranrunner.app.tracking.TrackingService
import com.imranrunner.core.analysis.Achievement
import com.imranrunner.core.analysis.PeriodSummary
import com.imranrunner.core.format.Formats
import com.imranrunner.core.model.UnitSystem
import com.imranrunner.core.tracking.EngineCheckpoint
import com.imranrunner.core.tracking.LiveStats
import com.imranrunner.core.tracking.Phase
import com.imranrunner.core.tracking.SignalQuality
import kotlin.math.abs

/** Every notification the app can show. Each kind has its own channel, so Android can silence it alone. */
object Notifications {
    const val TRACKING_ID = 1
    private const val INTERRUPTED_ID = 2
    private const val ACHIEVEMENT_ID = 3
    private const val GOAL_ID = 4
    private const val REMINDER_ID = 5
    private const val SUMMARY_ID = 6

    private const val TRACKING = "tracking"
    private const val REWARDS = "rewards"
    private const val REMINDERS = "reminders"

    fun createChannels(context: Context) {
        val manager = context.getSystemService(NotificationManager::class.java)
        fun channel(id: String, name: String, about: String, importance: Int) = NotificationChannel(id, name, importance).apply {
            description = about
            if (id == TRACKING) setShowBadge(false)
        }
        manager.createNotificationChannels(
            listOf(
                channel(TRACKING, "Recording", "Live distance and time while an activity is being recorded", NotificationManager.IMPORTANCE_LOW),
                channel(REWARDS, "Achievements and goals", "When you earn a badge or reach a goal", NotificationManager.IMPORTANCE_DEFAULT),
                channel(REMINDERS, "Reminders and weekly summary", "Running reminders and last week in numbers", NotificationManager.IMPORTANCE_DEFAULT),
            ),
        )
    }

    fun allowed(context: Context): Boolean =
        (Build.VERSION.SDK_INT < 33 || context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) && NotificationManagerCompat.from(context).areNotificationsEnabled()

    // region Recording

    fun tracking(context: Context, s: LiveStats, unit: UnitSystem): Notification {
        val running = s.phase == Phase.RECORDING
        val title = when (s.phase) {
            Phase.PAUSED -> "${s.activity.label} paused"
            Phase.AUTO_PAUSED -> "Auto paused. Move to continue"
            else -> "Recording your ${s.activity.noun}"
        }
        val rate = if (s.activity.isOnFoot) "${Formats.pace(s.averagePaceSecPerKm, unit)} ${unit.paceLabel}" else "${Formats.speed(s.averageSpeedMps, unit)} ${unit.speedLabel}"
        val text = buildList {
            add("${Formats.distance(s.distanceM, unit)} ${unit.distanceLabel}")
            // While running, Android itself counts the seconds; the text would always be behind.
            if (!running) add(Formats.duration(s.movingMs))
            add(rate)
            if (running && s.signal == SignalQuality.NONE) add("no GPS signal")
        }.joinToString("  ·  ")
        return NotificationCompat.Builder(context, TRACKING)
            .setSmallIcon(R.drawable.ic_notification)
            .setColor(LIME)
            .setContentTitle(title)
            .setContentText(text)
            .setContentIntent(open(context, MainActivity.OPEN_RUN, 10))
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setSilent(true)
            .setCategory(NotificationCompat.CATEGORY_WORKOUT)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
            .setShowWhen(running)
            .setUsesChronometer(running)
            .setWhen(System.currentTimeMillis() - s.movingMs)
            .apply {
                if (s.phase == Phase.PAUSED) {
                    addAction(R.drawable.ic_notify_resume, "Resume", command(context, TrackingService.ACTION_RESUME, 11))
                } else {
                    addAction(R.drawable.ic_notify_pause, "Pause", command(context, TrackingService.ACTION_PAUSE, 12))
                    addAction(R.drawable.ic_notify_lap, "Lap", command(context, TrackingService.ACTION_LAP, 13))
                }
            }
            .build()
    }

    fun updateTracking(context: Context, s: LiveStats, unit: UnitSystem) = post(context, TRACKING_ID, tracking(context, s, unit))

    /** The phone stopped the app and does not let it continue by itself. */
    fun interrupted(context: Context, checkpoint: EngineCheckpoint) = post(
        context, INTERRUPTED_ID,
        builder(context, REWARDS)
            .setContentTitle("Your ${checkpoint.config.activity.noun} was interrupted")
            .setContentText("${Formats.distance(checkpoint.distanceM, checkpoint.config.unit)} ${checkpoint.config.unit.distanceLabel} are safe. Tap to continue or finish.")
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setContentIntent(open(context, MainActivity.OPEN_RUN, 14))
            .build(),
    )

    fun clearInterrupted(context: Context) = NotificationManagerCompat.from(context).cancel(INTERRUPTED_ID)

    // endregion

    fun achievements(context: Context, earned: List<Achievement>) {
        if (earned.isEmpty()) return
        val one = earned.singleOrNull()
        post(
            context, ACHIEVEMENT_ID,
            builder(context, REWARDS)
                .setContentTitle(if (one != null) "Achievement unlocked: ${one.title}" else "${earned.size} achievements unlocked")
                .setContentText(one?.description ?: earned.joinToString(", ") { it.title })
                .setStyle(NotificationCompat.BigTextStyle())
                .setContentIntent(open(context, MainActivity.OPEN_ACHIEVEMENTS, 15))
                .build(),
        )
    }

    fun goalReached(context: Context, period: String, distanceM: Double, unit: UnitSystem) = post(
        context, GOAL_ID,
        builder(context, REWARDS)
            .setContentTitle("$period goal reached")
            .setContentText("${Formats.totalDistance(distanceM, unit)} ${unit.distanceLabel} so far. Strong work.")
            .setContentIntent(open(context, MainActivity.OPEN_HOME, 16))
            .build(),
    )

    fun reminder(context: Context, text: String) = post(
        context, REMINDER_ID,
        builder(context, REMINDERS).setContentTitle("Time to run").setContentText(text).setContentIntent(open(context, MainActivity.OPEN_RUN, 17)).build(),
    )

    fun weeklySummary(context: Context, last: PeriodSummary, before: PeriodSummary, unit: UnitSystem) {
        val amount = "${Formats.totalDistance(last.distanceM, unit)} ${unit.distanceLabel}"
        val count = if (last.count == 1) "1 activity" else "${last.count} activities"
        val difference = last.distanceM - before.distanceM
        val compared = when {
            before.count == 0 -> ""
            abs(difference) < 50 -> " About the same as the week before."
            else -> " ${Formats.totalDistance(abs(difference), unit)} ${unit.distanceLabel} ${if (difference > 0) "more" else "less"} than the week before."
        }
        post(
            context, SUMMARY_ID,
            builder(context, REMINDERS)
                .setContentTitle("Last week: $amount")
                .setContentText("$count in ${Formats.duration(last.movingMs)}.$compared")
                .setStyle(NotificationCompat.BigTextStyle())
                .setContentIntent(open(context, MainActivity.OPEN_STATS, 18))
                .build(),
        )
    }

    private fun builder(context: Context, channel: String) =
        NotificationCompat.Builder(context, channel).setSmallIcon(R.drawable.ic_notification).setColor(LIME).setAutoCancel(true)

    private fun open(context: Context, where: String, code: Int): PendingIntent = PendingIntent.getActivity(
        context, code,
        Intent(context, MainActivity::class.java).setAction(where).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
    )

    private fun command(context: Context, action: String, code: Int): PendingIntent = PendingIntent.getService(
        context, code, Intent(context, TrackingService::class.java).setAction(action), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
    )

    @SuppressLint("MissingPermission")
    private fun post(context: Context, id: Int, notification: Notification) {
        if (allowed(context)) NotificationManagerCompat.from(context).notify(id, notification)
    }

    private const val LIME = 0xFFC1FF38.toInt()
}
