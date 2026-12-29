package com.imranrunner.app.permissions

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import androidx.core.content.edit
import com.imranrunner.app.model.PermissionItem
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.model.PermissionState
import com.imranrunner.app.notify.Notifications
import com.imranrunner.app.tracking.LocationAccess
import com.imranrunner.app.tracking.MotionSensors

/** What Android currently allows, and how to ask for the rest. */
class Permissions(private val context: Context, private val access: LocationAccess, private val motion: MotionSensors) {
    /** Android never says that it stopped asking, so the app remembers when a question did not appear. */
    private val refused = context.getSharedPreferences("permissions", Context.MODE_PRIVATE)
    private val power = context.getSystemService(PowerManager::class.java)

    fun items(): List<PermissionItem> = PermissionKind.entries.map { PermissionItem(it, state(it)) }

    fun state(kind: PermissionKind): PermissionState = when (kind) {
        PermissionKind.LOCATION -> if (access.hasFine) PermissionState.GRANTED else ask(kind)
        PermissionKind.ACTIVITY -> when {
            !motion.hasSteps -> PermissionState.NOT_NEEDED
            motion.stepsAllowed -> PermissionState.GRANTED
            else -> ask(kind)
        }
        PermissionKind.NOTIFICATIONS -> when {
            Notifications.allowed(context) -> PermissionState.GRANTED
            Build.VERSION.SDK_INT < 33 -> PermissionState.SETTINGS
            else -> ask(kind)
        }
        PermissionKind.BATTERY -> if (power.isIgnoringBatteryOptimizations(context.packageName)) PermissionState.GRANTED else PermissionState.ASK
    }

    private fun ask(kind: PermissionKind) = if (refused.getBoolean(kind.name, false)) PermissionState.SETTINGS else PermissionState.ASK

    /** Android's names for [kind], or none when it has its own settings page. */
    fun names(kind: PermissionKind): Array<String> = when (kind) {
        PermissionKind.LOCATION -> arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
        PermissionKind.ACTIVITY -> if (Build.VERSION.SDK_INT >= 29) arrayOf(Manifest.permission.ACTIVITY_RECOGNITION) else emptyArray()
        PermissionKind.NOTIFICATIONS -> if (Build.VERSION.SDK_INT >= 33) arrayOf(Manifest.permission.POST_NOTIFICATIONS) else emptyArray()
        PermissionKind.BATTERY -> emptyArray()
    }

    /**
     * Learns from an answer. When the refusal came back faster than anybody can read, and Android sees no
     * reason to explain, it did not show its question at all: from now on only the settings can help.
     */
    fun answered(activity: Activity, kind: PermissionKind, tookMs: Long): Boolean {
        val granted = state(kind) == PermissionState.GRANTED
        val silent = !granted && tookMs < 450 && names(kind).none(activity::shouldShowRequestPermissionRationale)
        refused.edit { if (silent) putBoolean(kind.name, true) else remove(kind.name) }
        return !silent
    }

    fun appSettings(): Intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null))
    fun notificationSettings(): Intent = Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
    fun locationSettings(): Intent = Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS)

    /** Recording for hours with the screen off is exactly what this exception exists for. */
    @SuppressLint("BatteryLife")
    fun batteryRequest(): Intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.fromParts("package", context.packageName, null))

    val isPowerSaving: Boolean get() = power.isPowerSaveMode
}
