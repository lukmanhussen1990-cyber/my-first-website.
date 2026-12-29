package com.imranrunner.app.ui.nav

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.os.SystemClock
import androidx.activity.compose.LocalActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import com.imranrunner.app.di.AppContainer
import com.imranrunner.app.model.PermissionItem
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.model.PermissionState

/** The current permissions, and one function that asks for any of them in the way Android wants. */
@Stable
class PermissionRequester internal constructor(private val request: (PermissionKind) -> Unit) {
    var items by mutableStateOf<List<PermissionItem>>(emptyList())
        internal set

    fun allow(kind: PermissionKind) = request(kind)
    fun state(kind: PermissionKind): PermissionState = items.firstOrNull { it.kind == kind }?.state ?: PermissionState.ASK
}

@Composable
fun rememberPermissions(app: AppContainer, onAnswer: (PermissionKind) -> Unit = {}): PermissionRequester {
    val context = LocalContext.current
    val activity = LocalActivity.current
    var asked by rememberSaveable { mutableStateOf<PermissionKind?>(null) }
    var askedAt by remember { mutableStateOf(0L) }
    lateinit var requester: PermissionRequester

    fun open(intent: Intent) = try {
        context.startActivity(intent)
    } catch (_: ActivityNotFoundException) {
        context.startActivity(app.permissions.appSettings())
    }

    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
        val kind = asked ?: return@rememberLauncherForActivityResult
        asked = null
        val shown = activity == null || app.permissions.answered(activity, kind, SystemClock.elapsedRealtime() - askedAt)
        requester.items = app.permissions.items()
        app.tracking.accessChanged()
        if (!shown) open(if (kind == PermissionKind.NOTIFICATIONS) app.permissions.notificationSettings() else app.permissions.appSettings())
        onAnswer(kind)
    }
    requester = remember {
        PermissionRequester { kind ->
            val names = app.permissions.names(kind)
            when {
                kind == PermissionKind.BATTERY -> open(app.permissions.batteryRequest())
                app.permissions.state(kind) == PermissionState.SETTINGS || names.isEmpty() ->
                    open(if (kind == PermissionKind.NOTIFICATIONS) app.permissions.notificationSettings() else app.permissions.appSettings())
                else -> {
                    asked = kind
                    askedAt = SystemClock.elapsedRealtime()
                    launcher.launch(names)
                }
            }
        }.apply { items = app.permissions.items() }
    }
    // Things may have been changed in Android's settings in the meantime.
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) {
        requester.items = app.permissions.items()
        app.tracking.accessChanged()
    }
    return requester
}

/** Opens another app or a settings page and says so when the phone has none. */
fun Activity.open(intent: Intent, onMissing: () -> Unit = {}) {
    try {
        startActivity(intent)
    } catch (_: ActivityNotFoundException) {
        onMissing()
    } catch (_: SecurityException) {
        onMissing()
    }
}
