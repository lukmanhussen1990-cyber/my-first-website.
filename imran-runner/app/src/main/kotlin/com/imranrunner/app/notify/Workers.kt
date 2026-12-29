package com.imranrunner.app.notify

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.imranrunner.app.ImranRunnerApp
import com.imranrunner.app.model.NotificationSettings
import com.imranrunner.core.analysis.Statistics
import com.imranrunner.core.format.Formats
import java.time.DayOfWeek
import java.time.Duration
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZonedDateTime
import java.time.temporal.TemporalAdjusters

/**
 * Reminders and the weekly summary. Each one plans its own successor, so it follows the clock on the
 * wall through summer time and travel, which a fixed 24-hour repeat does not.
 */
object Schedules {
    private const val REMINDER = "reminder"
    private const val SUMMARY = "weekly-summary"

    /** Call when the app starts and whenever the settings change. */
    fun apply(context: Context, s: NotificationSettings) {
        reminder(context, s, ExistingWorkPolicy.REPLACE)
        summary(context, s, ExistingWorkPolicy.REPLACE)
    }

    internal fun reminder(context: Context, s: NotificationSettings, policy: ExistingWorkPolicy) {
        val now = ZonedDateTime.now()
        plan<ReminderWorker>(context, REMINDER, if (s.reminder) nextReminder(s, now) else null, now, policy)
    }

    internal fun summary(context: Context, s: NotificationSettings, policy: ExistingWorkPolicy) {
        val now = ZonedDateTime.now()
        plan<WeeklySummaryWorker>(context, SUMMARY, if (s.weeklySummary) nextSummary(now) else null, now, policy)
    }

    fun nextReminder(s: NotificationSettings, now: ZonedDateTime): ZonedDateTime? {
        val time = LocalTime.of(s.reminderHour.coerceIn(0, 23), s.reminderMinute.coerceIn(0, 59))
        return (0L..7L).map { now.toLocalDate().plusDays(it).atTime(time).atZone(now.zone) }.firstOrNull { it.dayOfWeek.value in s.reminderDays && it.isAfter(now) }
    }

    /** Monday morning, when the week before is complete. */
    fun nextSummary(now: ZonedDateTime): ZonedDateTime {
        val monday = now.toLocalDate().with(TemporalAdjusters.nextOrSame(DayOfWeek.MONDAY)).atTime(8, 30).atZone(now.zone)
        return if (monday.isAfter(now)) monday else monday.plusWeeks(1)
    }

    private inline fun <reified W : CoroutineWorker> plan(context: Context, name: String, at: ZonedDateTime?, now: ZonedDateTime, policy: ExistingWorkPolicy) {
        val work = WorkManager.getInstance(context)
        if (at == null) {
            work.cancelUniqueWork(name)
            return
        }
        work.enqueueUniqueWork(name, policy, OneTimeWorkRequestBuilder<W>().setInitialDelay(Duration.between(now, at)).build())
    }
}

class ReminderWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val app = (applicationContext as ImranRunnerApp).container
        val user = app.settings.current()
        val s = user.settings
        val today = LocalDate.now()
        val records = app.activities.current().map { it.record }
        // Nobody needs a reminder for something they are doing or have already done.
        val done = app.tracking.isRecording || records.any { it.localDate == today }
        if (s.notifications.reminder && today.dayOfWeek.value in s.notifications.reminderDays && !done) {
            val week = Statistics.week(records, today).summary.distanceM
            val left = s.weeklyGoalM - week
            val text = if (left > 0) "${Formats.totalDistance(left, s.unit)} ${s.unit.distanceLabel} left to reach your weekly goal." else "Your weekly goal is done. Every extra ${s.unit.spokenSingular} is a bonus."
            Notifications.reminder(applicationContext, text)
        }
        // Queued behind this run; replacing it would cancel the worker that is still busy.
        Schedules.reminder(applicationContext, s.notifications, ExistingWorkPolicy.APPEND_OR_REPLACE)
        return Result.success()
    }
}

class WeeklySummaryWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val app = (applicationContext as ImranRunnerApp).container
        val s = app.settings.current().settings
        val records = app.activities.current().map { it.record }
        val today = LocalDate.now()
        val last = Statistics.week(records, today.minusWeeks(1)).summary
        if (s.notifications.weeklySummary && last.count > 0) {
            Notifications.weeklySummary(applicationContext, last, Statistics.week(records, today.minusWeeks(2)).summary, s.unit)
        }
        Schedules.summary(applicationContext, s.notifications, ExistingWorkPolicy.APPEND_OR_REPLACE)
        return Result.success()
    }
}
